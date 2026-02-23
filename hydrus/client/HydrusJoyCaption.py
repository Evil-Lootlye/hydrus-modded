import os
import threading

from hydrus.core import HydrusConstants as HC

CAPTION_TYPE_MAP = {
    "Descriptive": [
        "Write a detailed description for this image.",
        "Write a detailed description for this image in {word_count} words or less.",
        "Write a {length} detailed description for this image.",
    ],
    "Descriptive (Casual)": [
        "Write a descriptive caption for this image in a casual tone.",
        "Write a descriptive caption for this image in a casual tone within {word_count} words.",
        "Write a {length} descriptive caption for this image in a casual tone.",
    ],
    "Straightforward": [
        "Write a straightforward caption for this image. Begin with the main subject and medium. Mention pivotal elements using confident, definite language. Focus on concrete details like color, shape, texture, and spatial relationships. Show how elements interact. Omit mood and speculative wording. If text is present, quote it exactly. Note any watermarks, signatures, or compression artifacts. Never mention what's absent, resolution, or unobservable details.",
        "Write a straightforward caption for this image within {word_count} words. Begin with the main subject and medium. Mention pivotal elements using confident, definite language. Focus on concrete details like color, shape, texture, and spatial relationships.",
        "Write a {length} straightforward caption for this image. Begin with the main subject and medium. Mention pivotal elements using confident, definite language. Focus on concrete details like color, shape, texture, and spatial relationships.",
    ],
    "Stable Diffusion Prompt": [
        "Output a stable diffusion prompt that is indistinguishable from a real stable diffusion prompt.",
        "Output a stable diffusion prompt that is indistinguishable from a real stable diffusion prompt. {word_count} words or less.",
        "Output a {length} stable diffusion prompt that is indistinguishable from a real stable diffusion prompt.",
    ],
    "MidJourney": [
        "Write a MidJourney prompt for this image.",
        "Write a MidJourney prompt for this image within {word_count} words.",
        "Write a {length} MidJourney prompt for this image.",
    ],
    "Danbooru tag list": [
        "Generate only comma-separated Danbooru tags (lowercase_underscores). Strict order: `artist:`, `copyright:`, `character:`, `meta:`, then general tags. Include counts (1girl), appearance, clothing, accessories, pose, expression, actions, background. Use precise Danbooru syntax. No extra text.",
        "Generate only comma-separated Danbooru tags (lowercase_underscores). Strict order: `artist:`, `copyright:`, `character:`, `meta:`, then general tags. Include counts (1girl), appearance, clothing, accessories, pose, expression, actions, background. Use precise Danbooru syntax. No extra text. {word_count} words or less.",
        "Generate only comma-separated Danbooru tags (lowercase_underscores). Strict order: `artist:`, `copyright:`, `character:`, `meta:`, then general tags. Include counts (1girl), appearance, clothing, accessories, pose, expression, actions, background. Use precise Danbooru syntax. No extra text. {length} length.",
    ],
    "e621 tag list": [
        "Write a comma-separated list of e621 tags in alphabetical order for this image. Start with the artist, copyright, character, species, meta, and lore tags (if any), prefixed by 'artist:', 'copyright:', 'character:', 'species:', 'meta:', and 'lore:'. Then all the general tags.",
        "Write a comma-separated list of e621 tags in alphabetical order for this image. Start with the artist, copyright, character, species, meta, and lore tags (if any). Keep it under {word_count} words.",
        "Write a {length} comma-separated list of e621 tags in alphabetical order for this image.",
    ],
    "Rule34 tag list": [
        "Write a comma-separated list of rule34 tags in alphabetical order for this image. Start with the artist, copyright, character, and meta tags (if any), prefixed by 'artist:', 'copyright:', 'character:', and 'meta:'. Then all the general tags.",
        "Write a comma-separated list of rule34 tags in alphabetical order for this image. Keep it under {word_count} words.",
        "Write a {length} comma-separated list of rule34 tags in alphabetical order for this image.",
    ],
    "Booru-like tag list": [
        "Write a list of Booru-like tags for this image.",
        "Write a list of Booru-like tags for this image within {word_count} words.",
        "Write a {length} list of Booru-like tags for this image.",
    ],
    "Art Critic": [
        "Analyze this image like an art critic would with information about its composition, style, symbolism, the use of color, light, any artistic movement it might belong to, etc.",
        "Analyze this image like an art critic would. Keep it within {word_count} words.",
        "Analyze this image like an art critic would. Keep it {length}.",
    ],
    "Product Listing": [
        "Write a caption for this image as though it were a product listing.",
        "Write a caption for this image as though it were a product listing. Keep it under {word_count} words.",
        "Write a {length} caption for this image as though it were a product listing.",
    ],
    "Social Media Post": [
        "Write a caption for this image as if it were being used for a social media post.",
        "Write a caption for this image as if it were being used for a social media post. Limit the caption to {word_count} words.",
        "Write a {length} caption for this image as if it were being used for a social media post.",
    ],
}

EXTRA_OPTIONS_MAP = {
    "refer_character_name": "If there is a person/character in the image you must refer to them as {name}.",
    "exclude_people_info": "Do NOT include information about people/characters that cannot be changed (like ethnicity, gender, etc), but do still include changeable attributes (like hair style).",
    "include_lighting": "Include information about lighting.",
    "include_camera_angle": "Include information about camera angle.",
    "include_watermark": "Include information about whether there is a watermark or not.",
    "include_JPEG_artifacts": "Include information about whether there are JPEG artifacts or not.",
    "include_exif": "If it is a photo you MUST include information about what camera was likely used and details such as aperture, shutter speed, ISO, etc.",
    "exclude_sexual": "Do NOT include anything sexual; keep it PG.",
    "exclude_image_resolution": "Do NOT mention the image's resolution.",
    "include_aesthetic_quality": "You MUST include information about the subjective aesthetic quality of the image from low to very high.",
    "include_composition_style": "Include information on the image's composition style, such as leading lines, rule of thirds, or symmetry.",
    "exclude_text": "Do NOT mention any text that is in the image.",
    "specify_depth_field": "Specify the depth of field and whether the background is in focus or blurred.",
    "specify_lighting_sources": "If applicable, mention the likely use of artificial or natural lighting sources.",
    "do_not_use_ambiguous_language": "Do NOT use any ambiguous language.",
    "include_nsfw": "Include whether the image is sfw, suggestive, or nsfw.",
    "only_describe_most_important_elements": "ONLY describe the most important elements of the image.",
    "do_not_include_artist_name_or_title": "If it is a work of art, do not include the artist's name or the title of the work.",
    "identify_image_orientation": "Identify the image orientation (portrait, landscape, or square) and aspect ratio if obvious.",
    "use_vulgar_slang_and_profanity": 'Use vulgar slang and profanity, such as (but not limited to) "fucking," "slut," "cock," etc.',
    "do_not_use_polite_euphemisms": "Do NOT use polite euphemisms - lean into blunt, casual phrasing.",
    "include_character_age": "Include information about the ages of any people/characters when applicable.",
    "include_camera_shot_type": "Mention whether the image depicts an extreme close-up, close-up, medium close-up, medium shot, cowboy shot, medium wide shot, wide shot, or extreme wide shot.",
    "exclude_mood_feeling": "Do not mention the mood/feeling/etc of the image.",
    "include_camera_vantage_height": "Explicitly specify the vantage height (eye-level, low-angle worm's-eye, bird's-eye, drone, rooftop, etc.).",
}

QUANTIZATION_CONFIGS = {
    "nf4": {
        "load_in_4bit": True,
        "bnb_4bit_quant_type": "nf4",
        "bnb_4bit_use_double_quant": True,
    },
    "int8": {
        "load_in_8bit": True,
    },
    "bf16": {},
}


class JoyCaptionModel:

    _instance = None
    _lock = threading.Lock()

    @classmethod
    def get_instance( cls, model_path = None, quantization = 'nf4', device = 'cuda' ):

        with cls._lock:

            if cls._instance is None:

                cls._instance = cls( model_path, quantization, device )


        return cls._instance


    def __init__( self, model_path, quantization, device ):

        import torch
        from transformers import AutoProcessor, LlavaForConditionalGeneration, BitsAndBytesConfig

        if model_path is None:

            model_path = os.path.join( HC.BASE_DIR, 'joycaption2', 'llama-joycaption-beta-one-hf-llava' )


        self.device = device
        self.processor = AutoProcessor.from_pretrained( model_path )

        if quantization == 'bf16':

            self.model = LlavaForConditionalGeneration.from_pretrained(
                model_path,
                torch_dtype = 'bfloat16',
                device_map = 'auto'
            )

        else:

            qnt_config = BitsAndBytesConfig(
                **QUANTIZATION_CONFIGS[ quantization ],
                llm_int8_skip_modules = [ 'vision_tower', 'multi_modal_projector' ],
            )

            if quantization == 'nf4':

                qnt_config.bnb_4bit_compute_dtype = torch.bfloat16


            self.model = LlavaForConditionalGeneration.from_pretrained(
                model_path,
                torch_dtype = 'auto',
                device_map = 'auto',
                quantization_config = qnt_config
            )


        self.model.eval()


    def caption_image( self, pil_image, system_prompt, prompt, max_new_tokens = 512, temperature = 0.6, top_p = 0.9, top_k = 0 ):

        import torch

        convo = [
            {
                "role": "system",
                "content": system_prompt.strip(),
            },
            {
                "role": "user",
                "content": prompt.strip(),
            },
        ]

        convo_string = self.processor.apply_chat_template( convo, tokenize = False, add_generation_prompt = True )

        inputs = self.processor( text = [ convo_string ], images = [ pil_image ], return_tensors = "pt" ).to( 'cuda' )
        inputs[ 'pixel_values' ] = inputs[ 'pixel_values' ].to( torch.bfloat16 )

        with torch.inference_mode():

            generate_ids = self.model.generate(
                **inputs,
                max_new_tokens = max_new_tokens,
                do_sample = True if temperature > 0 else False,
                suppress_tokens = None,
                use_cache = True,
                temperature = temperature,
                top_k = None if top_k == 0 else top_k,
                top_p = top_p,
            )[ 0 ]


        generate_ids = generate_ids[ inputs[ 'input_ids' ].shape[ 1 ]: ]

        caption = self.processor.tokenizer.decode( generate_ids, skip_special_tokens = True, clean_up_tokenization_spaces = False )

        return caption.strip()


    @staticmethod
    def build_prompt( caption_type, caption_length, extra_options_list = None, user_prompt = '', character_name = '' ):

        if user_prompt and user_prompt.strip():

            prompt = user_prompt.strip()

        else:

            if caption_length == 'any':

                map_idx = 0

            elif isinstance( caption_length, str ) and caption_length.isdigit():

                map_idx = 1

            else:

                map_idx = 2


            prompt = CAPTION_TYPE_MAP[ caption_type ][ map_idx ]


        if extra_options_list:

            extra_strings = []

            for key in extra_options_list:

                if key in EXTRA_OPTIONS_MAP:

                    extra_strings.append( EXTRA_OPTIONS_MAP[ key ] )


            if extra_strings:

                prompt += ' ' + ' '.join( extra_strings )


        return prompt.format(
            name = character_name if character_name else '{NAME}',
            length = caption_length,
            word_count = caption_length,
        )


    @staticmethod
    def parse_tags( caption_text, min_length = 2, max_length = 100, remove_dupes = True ):

        tags = [ tag.strip() for tag in caption_text.split( ',' ) ]

        tags = [ tag for tag in tags if len( tag ) >= min_length and len( tag ) <= max_length ]

        if remove_dupes:

            seen = set()
            unique_tags = []

            for tag in tags:

                tag_lower = tag.lower()

                if tag_lower not in seen:

                    seen.add( tag_lower )
                    unique_tags.append( tag )


            tags = unique_tags


        return tags
