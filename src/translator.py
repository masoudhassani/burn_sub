import os
import pysrt
import google.generativeai as genai
import json
import time
from typing import Optional, List, Dict
from tqdm import tqdm

class Translator:
    """
    Handles translation of subtitles using Google's Gemini API.
    """

    def __init__(self, api_key: str):
        """
        Initialize the translator.

        Args:
            api_key (str): Google Gemini API Key.
        """
        if not api_key:
            raise ValueError("API Key is required for translation.")
        
        genai.configure(api_key=api_key)
        
        # Get model from env or default to None
        env_model = os.getenv("GEMINI_MODEL")
        
        # Define priority list of models to try
        models_to_try = []
        if env_model:
            models_to_try.append(env_model)
        
        # Add defaults
        models_to_try.extend(['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-flash', 'gemini-pro'])
        
        # Remove duplicates
        seen = set()
        unique_models = [x for x in models_to_try if not (x in seen or seen.add(x))]
        
        self.model = None
        
        for model_name in unique_models:
            try:
                print(f"Initializing Gemini model: {model_name}")
                self.model = genai.GenerativeModel(model_name)
                break 
            except Exception as e:
                print(f"Failed to initialize {model_name}: {e}")
                continue
        
        if not self.model:
             print("Warning: All model initialization attempts failed. Defaulting to gemini-pro.")
             self.model = genai.GenerativeModel('gemini-pro')

    def translate_subtitle(self, input_path: str, output_path: str, target_language: str = "Persian", batch_size: int = None):
        """
        Translate the given subtitle file to the target language using batch processing.

        Args:
            input_path (str): Path to the input SRT file.
            output_path (str): Path to save the translated SRT file.
            target_language (str): Target language for translation.
            batch_size (int): Number of subtitles to translate in one batch. If None, reads from env or defaults to 50.
        """
        if not os.path.exists(input_path):
             raise FileNotFoundError(f"Input subtitle file not found: {input_path}")
        
        # Determine batch size: argument > env var > default
        if batch_size is None:
            env_batch_size = os.getenv("TRANSLATION_BATCH_SIZE")
            if env_batch_size:
                try:
                    batch_size = int(env_batch_size)
                except ValueError:
                    print(f"Warning: Invalid TRANSLATION_BATCH_SIZE '{env_batch_size}', defaulting to 50.")
                    batch_size = 50
            else:
                batch_size = 50

        subs = pysrt.open(input_path)
        print(f"Translating {len(subs)} subtitles to {target_language} using model: {self.model.model_name}")
        print(f"Batch size: {batch_size}")

        # Prepare batches
        batches = []
        current_batch = []
        
        for i, sub in enumerate(subs):
            if sub.text.strip():
                current_batch.append({'index': i, 'text': sub.text})
            
            if len(current_batch) >= batch_size:
                batches.append(current_batch)
                current_batch = []
        
        if current_batch:
            batches.append(current_batch)

        # Process batches with progress bar
        for batch in tqdm(batches, desc="Translating batches", unit="batch"):
            self._process_batch(batch, subs, target_language)
            # Small delay to respect rate limits if needed, though usually not needed for 1.5/2.0 flash
            # time.sleep(0.5) 

        subs.save(output_path, encoding='utf-8')
        print(f"Translation saved to {output_path}")
        return output_path

    def _process_batch(self, batch: List[Dict], subs_obj: pysrt.SubRipFile, target_language: str):
        """
        Helper to process a single batch of subtitles.
        """
        if not batch:
            return

        # Construct prompt input
        input_data = {str(item['index']): item['text'] for item in batch}
        json_input = json.dumps(input_data, ensure_ascii=False)
        
        prompt = f"""
You are a professional translator. Translate the following JSON object of subtitle lines from English to {target_language}.
Do not translate technical terms if they are commonly used in English in the target context, but ensure the text flows naturally.
Maintain the tone and context.
IMPORTANT: Return ONLY a valid JSON object where keys are the same IDs as input and values are the translated text.
Do not include markdown formatting (like ```json ... ```) or any explanation.

Input JSON:
{json_input}
"""
        try:
            response = self.model.generate_content(prompt)
            if not response.text:
                print("Warning: Empty response for batch.")
                return

            # Clean response text (sometimes models add markdown code blocks)
            cleaned_text = response.text.strip()
            if cleaned_text.startswith("```json"):
                cleaned_text = cleaned_text[7:]
            if cleaned_text.startswith("```"):
                cleaned_text = cleaned_text[3:]
            if cleaned_text.endswith("```"):
                cleaned_text = cleaned_text[:-3]
            
            cleaned_text = cleaned_text.strip()

            try:
                translated_data = json.loads(cleaned_text)
                
                # Update subtitles
                for str_index, translated_text in translated_data.items():
                    index = int(str_index)
                    if index < len(subs_obj):
                        subs_obj[index].text = translated_text
                    
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON response: {e}")
                print(f"Response was: {cleaned_text[:200]}...") # Print first 200 chars for debug
                # Fallback: try to recover or just skip this batch
                pass

        except Exception as e:
            print(f"Error translating batch: {e}")
            # Could implement retry logic here
