import os
import zipfile
import tarfile

from hydrus.core import HydrusConstants as HC

# Build set of known media extensions from mime_ext_lookup
KNOWN_MEDIA_EXTENSIONS = set()

for mime_type in list( HC.IMAGES ) + list( HC.ANIMATIONS ) + list( HC.VIDEO ) + list( HC.AUDIO ) + list( HC.APPLICATIONS ):

    ext = HC.mime_ext_lookup.get( mime_type, None )

    if ext is not None:

        KNOWN_MEDIA_EXTENSIONS.add( ext.lower() )



def _IsMediaFile( filename ):

    ( _, ext ) = os.path.splitext( filename )

    return ext.lower() in KNOWN_MEDIA_EXTENSIONS


def ScanArchiveForMedia( archive_path, mime ):

    results = []

    if mime == HC.APPLICATION_ZIP:

        try:

            with zipfile.ZipFile( archive_path, 'r' ) as zf:

                for name in zf.namelist():

                    if not name.endswith( '/' ) and _IsMediaFile( name ):

                        results.append( name )


        except Exception:

            pass


    elif mime == HC.APPLICATION_RAR:

        try:

            import rarfile

            with rarfile.RarFile( archive_path, 'r' ) as rf:

                for name in rf.namelist():

                    if not name.endswith( '/' ) and _IsMediaFile( name ):

                        results.append( name )


        except Exception:

            pass


    elif mime == HC.APPLICATION_GZIP:

        try:

            with tarfile.open( archive_path, 'r:*' ) as tf:

                for member in tf.getmembers():

                    if member.isfile() and _IsMediaFile( member.name ):

                        results.append( member.name )


        except Exception:

            pass


    elif mime == HC.APPLICATION_7Z:

        # 7z requires external tools, skip for now
        pass


    return results


def ArchiveNeedsPassword( archive_path, mime ):

    if mime == HC.APPLICATION_ZIP:

        try:

            with zipfile.ZipFile( archive_path, 'r' ) as zf:

                for info in zf.infolist():

                    if info.flag_bits & 0x1:

                        return True


        except Exception:

            pass


    elif mime == HC.APPLICATION_RAR:

        try:

            import rarfile

            with rarfile.RarFile( archive_path, 'r' ) as rf:

                return rf.needs_password()


        except Exception:

            pass


    return False


def ExtractMediaFromArchive( archive_path, mime, internal_paths, extract_dir, password = None ):

    extracted_files = []

    if mime == HC.APPLICATION_ZIP:

        try:

            with zipfile.ZipFile( archive_path, 'r' ) as zf:

                if password is not None:

                    zf.setpassword( password.encode( 'utf-8' ) )


                for name in internal_paths:

                    try:

                        zf.extract( name, extract_dir )
                        extracted_files.append( os.path.join( extract_dir, name ) )

                    except Exception:

                        pass


        except Exception:

            pass


    elif mime == HC.APPLICATION_RAR:

        try:

            import rarfile

            with rarfile.RarFile( archive_path, 'r' ) as rf:

                if password is not None:

                    rf.setpassword( password )


                for name in internal_paths:

                    try:

                        rf.extract( name, extract_dir )
                        extracted_files.append( os.path.join( extract_dir, name ) )

                    except Exception:

                        pass


        except Exception:

            pass


    elif mime == HC.APPLICATION_GZIP:

        try:

            with tarfile.open( archive_path, 'r:*' ) as tf:

                for name in internal_paths:

                    try:

                        member = tf.getmember( name )

                        tf.extract( member, extract_dir, filter = 'data' )
                        extracted_files.append( os.path.join( extract_dir, name ) )

                    except Exception:

                        pass


        except Exception:

            pass


    return extracted_files
