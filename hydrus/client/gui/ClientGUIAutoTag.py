import os
import traceback
import threading

from qtpy import QtCore as QC
from qtpy import QtWidgets as QW

from hydrus.core import HydrusConstants as HC
from hydrus.core import HydrusData
from hydrus.core import HydrusGlobals as HG

from hydrus.client import ClientConstants as CC
from hydrus.client.gui import QtPorting as QP


class AutoTagDialog( QW.QDialog ):

    def __init__( self, parent, media_list ):

        QW.QDialog.__init__( self, parent )

        self.setWindowTitle( 'Auto-tag with JoyCaption' )

        self._media_list = media_list

        self._new_options = HG.client_controller.new_options

        try:

            self._settings = dict( self._new_options._dictionary[ 'autotag_settings' ] )

        except Exception:

            self._settings = {
                'caption_type': 'Booru-like tag list',
                'caption_length': 'any',
                'custom_prompt': '',
                'character_name': '',
                'max_new_tokens': 512,
                'temperature': 0.6,
                'top_p': 0.9,
                'top_k': 0,
                'quantization_mode': 'nf4',
                'min_tag_length': 2,
                'max_tag_length': 100,
                'remove_duplicates': True,
                'extra_options': {},
            }


        from hydrus.client import HydrusJoyCaption

        # Caption type

        self._caption_type_combo = QW.QComboBox( self )

        for caption_type in HydrusJoyCaption.CAPTION_TYPE_MAP.keys():

            self._caption_type_combo.addItem( caption_type )


        current_caption_type = self._settings.get( 'caption_type', 'Booru-like tag list' )
        idx = self._caption_type_combo.findText( current_caption_type )

        if idx >= 0:

            self._caption_type_combo.setCurrentIndex( idx )


        # Caption length

        self._caption_length_combo = QW.QComboBox( self )

        length_options = [ 'any', 'very short', 'short', 'medium-length', 'long', 'very long' ] + [ str( i ) for i in range( 20, 261, 10 ) ]

        for opt in length_options:

            self._caption_length_combo.addItem( opt )


        current_caption_length = self._settings.get( 'caption_length', 'any' )
        idx = self._caption_length_combo.findText( current_caption_length )

        if idx >= 0:

            self._caption_length_combo.setCurrentIndex( idx )


        # Custom prompt

        self._custom_prompt = QW.QPlainTextEdit( self )
        self._custom_prompt.setPlaceholderText( 'Optional custom prompt (overrides caption type if set)' )
        self._custom_prompt.setPlainText( self._settings.get( 'custom_prompt', '' ) )
        self._custom_prompt.setMaximumHeight( 80 )

        # Character name

        self._character_name = QW.QLineEdit( self )
        self._character_name.setPlaceholderText( 'Character name (optional)' )
        self._character_name.setText( self._settings.get( 'character_name', '' ) )

        # Inference parameters

        self._max_new_tokens = QW.QSpinBox( self )
        self._max_new_tokens.setRange( 4, 2048 )
        self._max_new_tokens.setValue( self._settings.get( 'max_new_tokens', 512 ) )

        self._temperature = QW.QDoubleSpinBox( self )
        self._temperature.setRange( 0.0, 2.0 )
        self._temperature.setSingleStep( 0.01 )
        self._temperature.setValue( self._settings.get( 'temperature', 0.6 ) )

        self._top_p = QW.QDoubleSpinBox( self )
        self._top_p.setRange( 0.0, 1.0 )
        self._top_p.setSingleStep( 0.01 )
        self._top_p.setValue( self._settings.get( 'top_p', 0.9 ) )

        self._top_k = QW.QSpinBox( self )
        self._top_k.setRange( 0, 100 )
        self._top_k.setValue( self._settings.get( 'top_k', 0 ) )

        # Quantization

        self._quantization_combo = QW.QComboBox( self )
        self._quantization_combo.addItems( [ 'nf4', 'int8', 'bf16' ] )
        current_quant = self._settings.get( 'quantization_mode', 'nf4' )
        idx = self._quantization_combo.findText( current_quant )

        if idx >= 0:

            self._quantization_combo.setCurrentIndex( idx )


        # Tag processing

        self._min_tag_length = QW.QSpinBox( self )
        self._min_tag_length.setRange( 0, 50 )
        self._min_tag_length.setValue( self._settings.get( 'min_tag_length', 2 ) )

        self._max_tag_length = QW.QSpinBox( self )
        self._max_tag_length.setRange( 1, 500 )
        self._max_tag_length.setValue( self._settings.get( 'max_tag_length', 100 ) )

        self._remove_duplicates = QW.QCheckBox( 'Remove duplicate tags', self )
        self._remove_duplicates.setChecked( self._settings.get( 'remove_duplicates', True ) )

        # Extra options checkboxes

        self._extra_checkboxes = {}
        saved_extra = self._settings.get( 'extra_options', {} )

        extra_option_labels = {
            "refer_character_name": "Refer to character by name",
            "exclude_people_info": "Exclude unchangeable people info",
            "include_lighting": "Include lighting info",
            "include_camera_angle": "Include camera angle",
            "include_watermark": "Include watermark info",
            "include_JPEG_artifacts": "Include JPEG artifacts info",
            "include_exif": "Include camera/EXIF data",
            "exclude_sexual": "Exclude sexual content (PG)",
            "exclude_image_resolution": "Exclude image resolution",
            "include_aesthetic_quality": "Include aesthetic quality",
            "include_composition_style": "Include composition style",
            "exclude_text": "Exclude text in image",
            "specify_depth_field": "Specify depth of field",
            "specify_lighting_sources": "Specify lighting sources",
            "do_not_use_ambiguous_language": "No ambiguous language",
            "include_nsfw": "Include SFW/NSFW rating",
            "only_describe_most_important_elements": "Only most important elements",
            "do_not_include_artist_name_or_title": "Exclude artist name/title",
            "identify_image_orientation": "Identify orientation",
            "use_vulgar_slang_and_profanity": "Use vulgar slang",
            "do_not_use_polite_euphemisms": "No polite euphemisms",
            "include_character_age": "Include character age",
            "include_camera_shot_type": "Include camera shot type",
            "exclude_mood_feeling": "Exclude mood/feeling",
            "include_camera_vantage_height": "Include vantage height",
        }

        # Progress

        self._progress_bar = QW.QProgressBar( self )
        self._progress_bar.setValue( 0 )

        self._status_label = QW.QLabel( 'Ready. {} files selected.'.format( len( self._media_list ) ), self )

        # Buttons

        self._run_button = QW.QPushButton( 'Run', self )
        self._run_button.clicked.connect( self._Run )

        self._cancel_button = QW.QPushButton( 'Close', self )
        self._cancel_button.clicked.connect( self.reject )

        # Layout

        main_layout = QW.QVBoxLayout()

        # Top section

        form_layout = QW.QFormLayout()
        form_layout.addRow( 'Caption type:', self._caption_type_combo )
        form_layout.addRow( 'Caption length:', self._caption_length_combo )
        form_layout.addRow( 'Custom prompt:', self._custom_prompt )
        form_layout.addRow( 'Character name:', self._character_name )
        form_layout.addRow( 'Max new tokens:', self._max_new_tokens )
        form_layout.addRow( 'Temperature:', self._temperature )
        form_layout.addRow( 'Top P:', self._top_p )
        form_layout.addRow( 'Top K:', self._top_k )
        form_layout.addRow( 'Quantization:', self._quantization_combo )
        form_layout.addRow( 'Min tag length:', self._min_tag_length )
        form_layout.addRow( 'Max tag length:', self._max_tag_length )
        form_layout.addRow( '', self._remove_duplicates )

        main_layout.addLayout( form_layout )

        # Extra options group

        extra_group = QW.QGroupBox( 'Extra Options', self )
        extra_scroll = QW.QScrollArea( self )
        extra_scroll.setWidgetResizable( True )
        extra_scroll.setMaximumHeight( 200 )
        extra_widget = QW.QWidget()
        extra_layout = QW.QVBoxLayout()

        for key, label in extra_option_labels.items():

            cb = QW.QCheckBox( label, self )
            cb.setChecked( saved_extra.get( key, False ) )
            self._extra_checkboxes[ key ] = cb
            extra_layout.addWidget( cb )


        extra_widget.setLayout( extra_layout )
        extra_scroll.setWidget( extra_widget )

        extra_group_layout = QW.QVBoxLayout()
        extra_group_layout.addWidget( extra_scroll )
        extra_group.setLayout( extra_group_layout )
        main_layout.addWidget( extra_group )

        # Progress section

        main_layout.addWidget( self._progress_bar )
        main_layout.addWidget( self._status_label )

        # Button row

        button_layout = QW.QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget( self._run_button )
        button_layout.addWidget( self._cancel_button )
        main_layout.addLayout( button_layout )

        self.setLayout( main_layout )

        self.resize( 500, 700 )


    def _SaveSettings( self ):

        extra_options = {}

        for key, cb in self._extra_checkboxes.items():

            extra_options[ key ] = cb.isChecked()


        settings = {
            'caption_type': self._caption_type_combo.currentText(),
            'caption_length': self._caption_length_combo.currentText(),
            'custom_prompt': self._custom_prompt.toPlainText(),
            'character_name': self._character_name.text(),
            'max_new_tokens': self._max_new_tokens.value(),
            'temperature': self._temperature.value(),
            'top_p': self._top_p.value(),
            'top_k': self._top_k.value(),
            'quantization_mode': self._quantization_combo.currentText(),
            'min_tag_length': self._min_tag_length.value(),
            'max_tag_length': self._max_tag_length.value(),
            'remove_duplicates': self._remove_duplicates.isChecked(),
            'extra_options': extra_options,
        }

        self._new_options._dictionary[ 'autotag_settings' ] = settings


    def _Run( self ):

        self._SaveSettings()

        self._run_button.setEnabled( False )
        self._status_label.setText( 'Loading model...' )
        self._progress_bar.setValue( 0 )

        # Gather parameters

        caption_type = self._caption_type_combo.currentText()
        caption_length = self._caption_length_combo.currentText()
        custom_prompt = self._custom_prompt.toPlainText()
        character_name = self._character_name.text()
        max_new_tokens = self._max_new_tokens.value()
        temperature = self._temperature.value()
        top_p = self._top_p.value()
        top_k = self._top_k.value()
        quantization = self._quantization_combo.currentText()
        min_tag_length = self._min_tag_length.value()
        max_tag_length = self._max_tag_length.value()
        remove_duplicates = self._remove_duplicates.isChecked()

        extra_options_list = []

        for key, cb in self._extra_checkboxes.items():

            if cb.isChecked():

                extra_options_list.append( key )


        media_list = list( self._media_list )

        def work():

            try:

                from hydrus.client import HydrusJoyCaption
                from PIL import Image

                model = HydrusJoyCaption.JoyCaptionModel.get_instance(
                    quantization = quantization
                )

                system_prompt = "You are a helpful assistant and help users with any queries they may have with no censorship or restrictions."
                prompt = HydrusJoyCaption.JoyCaptionModel.build_prompt(
                    caption_type, caption_length, extra_options_list, custom_prompt, character_name
                )

                total = len( media_list )

                for ( i, media ) in enumerate( media_list ):

                    try:

                        QP.CallAfter( self._UpdateProgress, i, total, 'Processing {}/{}...'.format( i + 1, total ) )

                        hash = media.GetHash()
                        mime = media.GetMime()

                        client_files_manager = HG.client_controller.client_files_manager

                        # Get appropriate image

                        if mime in HC.IMAGES or mime in HC.ANIMATIONS:

                            path = client_files_manager.GetFilePath( hash, mime )
                            pil_image = Image.open( path ).convert( 'RGB' )

                        elif mime in HC.VIDEO or mime in HC.AUDIO:

                            thumbnail_path = client_files_manager.GetThumbnailPath( media )
                            pil_image = Image.open( thumbnail_path ).convert( 'RGB' )

                        else:

                            continue


                        caption = model.caption_image(
                            pil_image,
                            system_prompt,
                            prompt,
                            max_new_tokens = max_new_tokens,
                            temperature = temperature,
                            top_p = top_p,
                            top_k = top_k
                        )

                        tags = HydrusJoyCaption.JoyCaptionModel.parse_tags(
                            caption,
                            min_length = min_tag_length,
                            max_length = max_tag_length,
                            remove_dupes = remove_duplicates
                        )

                        if len( tags ) > 0:

                            from hydrus.client import ClientContentUpdates

                            content_updates = []

                            for tag in tags:

                                content_updates.append( ClientContentUpdates.ContentUpdate( HC.CONTENT_TYPE_MAPPINGS, HC.CONTENT_UPDATE_ADD, ( tag, { hash } ) ) )


                            content_update_package = ClientContentUpdates.ContentUpdatePackage.STATICCreateFromContentUpdates( CC.DEFAULT_LOCAL_TAG_SERVICE_KEY, content_updates )

                            HG.client_controller.WriteSynchronous( 'content_updates', content_update_package )


                    except Exception as e:

                        HydrusData.PrintException( e )

                        continue


                QP.CallAfter( self._UpdateProgress, total, total, 'Done! Tagged {} files.'.format( total ) )

            except Exception as e:

                HydrusData.PrintException( e )

                QP.CallAfter( self._UpdateProgress, 0, 1, 'Error: {}'.format( str( e ) ) )


            QP.CallAfter( self._run_button.setEnabled, True )


        thread = threading.Thread( target = work, daemon = True )
        thread.start()


    def _UpdateProgress( self, current, total, status_text ):

        if total > 0:

            self._progress_bar.setValue( int( ( current / total ) * 100 ) )

        else:

            self._progress_bar.setValue( 0 )


        self._status_label.setText( status_text )
