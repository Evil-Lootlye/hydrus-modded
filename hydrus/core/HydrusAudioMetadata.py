import subprocess
import struct

from hydrus.core import HydrusConstants as HC
from hydrus.core import HydrusData
from hydrus.core import HydrusVideoHandling


def ExtractAudioMetadata( path ):
    """Returns ( tags_dict, album_art_bytes_or_None ).

    tags_dict maps namespace strings to values, e.g. { 'title': 'Song Name', 'creator': 'Artist' }.
    album_art_bytes is the raw bytes of an embedded cover image, or None.
    """

    tags_dict = {}
    album_art_bytes = None

    try:

        import mutagen

        audio_file = mutagen.File( path )

        if audio_file is None:

            return ( tags_dict, album_art_bytes )


        # Extract album art first

        # ID3 tags (MP3)
        if hasattr( audio_file, 'tags' ) and audio_file.tags is not None:

            # MP3 / ID3
            for key in audio_file.tags.keys():

                if key.startswith( 'APIC' ):

                    album_art_bytes = audio_file.tags[ key ].data
                    break


            # FLAC
            if album_art_bytes is None and hasattr( audio_file, 'pictures' ):

                pictures = audio_file.pictures

                if len( pictures ) > 0:

                    album_art_bytes = pictures[ 0 ].data



            # OGG / Vorbis
            if album_art_bytes is None:

                for key in ( 'metadata_block_picture', ):

                    if key in audio_file.tags:

                        import base64

                        try:

                            from mutagen.flac import Picture

                            picture_data = base64.b64decode( audio_file.tags[ key ][ 0 ] )
                            picture = Picture( picture_data )
                            album_art_bytes = picture.data

                        except Exception:

                            pass


                        break



            # MP4 / M4A
            if album_art_bytes is None and hasattr( audio_file.tags, '__contains__' ):

                for key in ( 'covr', ):

                    if key in audio_file.tags:

                        covers = audio_file.tags[ key ]

                        if len( covers ) > 0:

                            album_art_bytes = bytes( covers[ 0 ] )


                        break



        # Extract text metadata
        # Map from common tag keys to our namespace names
        tag_mapping = {
            'title': 'title',
            'TIT2': 'title',
            '\xa9nam': 'title',
            'artist': 'creator',
            'TPE1': 'creator',
            '\xa9ART': 'creator',
            'album': 'album',
            'TALB': 'album',
            '\xa9alb': 'album',
            'genre': 'genre',
            'TCON': 'genre',
            '\xa9gen': 'genre',
            'date': 'year',
            'TDRC': 'year',
            '\xa9day': 'year',
            'tracknumber': 'track',
            'TRCK': 'track',
            'trkn': 'track',
            'albumartist': 'album_artist',
            'TPE2': 'album_artist',
            'aART': 'album_artist',
        }

        if hasattr( audio_file, 'tags' ) and audio_file.tags is not None:

            for tag_key, namespace in tag_mapping.items():

                if namespace in tags_dict:

                    continue


                if tag_key in audio_file.tags:

                    value = audio_file.tags[ tag_key ]

                    if isinstance( value, list ) and len( value ) > 0:

                        value = value[ 0 ]


                    value = str( value ).strip()

                    if len( value ) > 0:

                        tags_dict[ namespace ] = value




        # Also try the easy-access interface that some mutagen formats provide
        if hasattr( audio_file, 'info' ):

            pass  # Duration etc. already handled by ffmpeg


    except ImportError:

        HydrusData.Print( 'Could not extract audio metadata: the "mutagen" library is not installed. Install it with: pip install mutagen' )

    except Exception as e:

        HydrusData.Print( 'Problem extracting audio metadata from "{}":'.format( path ) )
        HydrusData.PrintException( e )


    return ( tags_dict, album_art_bytes )



def GenerateWaveformThumbnail( path, target_resolution = ( 1920, 1080 ) ):
    """Generates a symmetric waveform thumbnail as a numpy array (RGB).

    Uses ffmpeg to decode audio to raw PCM, then draws a waveform image.
    """

    ( target_width, target_height ) = target_resolution

    # Decode audio to raw PCM mono 16-bit using ffmpeg
    cmd = [
        HydrusVideoHandling.FFMPEG_PATH,
        '-i', path,
        '-ac', '1',          # mono
        '-f', 's16le',       # signed 16-bit little-endian PCM
        '-acodec', 'pcm_s16le',
        '-ar', '22050',      # sample rate - 22050 is enough for waveform visualization
        '-v', 'quiet',
        '-'
    ]

    try:

        process = subprocess.run( cmd, capture_output = True, timeout = 60 )

        raw_audio = process.stdout

    except Exception as e:

        HydrusData.Print( 'Problem decoding audio for waveform from "{}":'.format( path ) )
        HydrusData.PrintException( e )

        raise


    if len( raw_audio ) < 4:

        raise Exception( 'No audio data decoded from "{}".'.format( path ) )


    # Parse 16-bit samples
    num_samples = len( raw_audio ) // 2
    samples = []

    for i in range( num_samples ):

        sample = struct.unpack_from( '<h', raw_audio, i * 2 )[ 0 ]
        samples.append( sample )


    # Divide samples into bins (one per horizontal pixel)
    num_bins = target_width
    bin_size = max( 1, num_samples // num_bins )

    amplitudes = []

    for i in range( num_bins ):

        start = i * bin_size
        end = min( start + bin_size, num_samples )

        if start >= num_samples:

            amplitudes.append( 0.0 )
            continue


        bin_samples = samples[ start:end ]

        # Use RMS for better representation
        rms = 0.0

        for s in bin_samples:

            rms += s * s


        rms = ( rms / len( bin_samples ) ) ** 0.5
        amplitudes.append( rms )


    # Apply dynamic range compression to prevent long files from looking flat
    # power < 1 compresses peaks, making quiet parts more visible
    max_amp = max( amplitudes ) if amplitudes else 1.0

    if max_amp == 0:

        max_amp = 1.0


    compressed = []

    for amp in amplitudes:

        normalized = amp / max_amp
        # Apply compression: power of 0.4 compresses dynamic range
        sign = 1.0 if normalized >= 0 else -1.0
        compressed_val = sign * ( abs( normalized ) ** 0.4 )
        compressed.append( compressed_val )


    # Normalize to 0-1 range
    max_compressed = max( abs( v ) for v in compressed ) if compressed else 1.0

    if max_compressed == 0:

        max_compressed = 1.0


    normalized_amps = [ v / max_compressed for v in compressed ]

    # Draw the waveform image
    # Background color: dark (#1a1a2e)
    bg_r, bg_g, bg_b = 26, 26, 46
    # Waveform color: vibrant (#e94560)
    wave_r, wave_g, wave_b = 233, 69, 96

    # Create pixel buffer as flat list of RGB values
    pixel_data = []

    center_y = target_height // 2

    for y in range( target_height ):

        for x in range( target_width ):

            if x < len( normalized_amps ):

                amp = abs( normalized_amps[ x ] )

            else:

                amp = 0.0


            # Height of waveform bar at this x position
            bar_height = int( amp * center_y * 0.9 )  # 90% of half-height max

            dist_from_center = abs( y - center_y )

            if dist_from_center <= bar_height:

                # Gradient: brighter near center, darker at edges
                intensity = 1.0 - ( dist_from_center / max( bar_height, 1 ) ) * 0.3
                r = int( wave_r * intensity )
                g = int( wave_g * intensity )
                b = int( wave_b * intensity )
                pixel_data.extend( [ r, g, b ] )

            else:

                pixel_data.extend( [ bg_r, bg_g, bg_b ] )


    # Convert to numpy array
    try:

        import numpy as np

        image = np.array( pixel_data, dtype = np.uint8 ).reshape( ( target_height, target_width, 3 ) )

        return image

    except ImportError:

        raise Exception( 'numpy is required for waveform thumbnail generation' )

