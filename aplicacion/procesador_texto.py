"""Normaliza, tokeniza y aplica stopwords y stemming al texto en español."""

import re
from typing import List
import nltk
from nltk.corpus import stopwords
from nltk.stem.snowball import SnowballStemmer

class TextProcessor:
    """
    Canalización (pipeline) de preprocesamiento de texto en español para Recuperación de Información.

    Pasos del procesamiento:
      1. Conversión a minúsculas.
      2. Limpieza de caracteres especiales, puntuación y números usando expresiones regulares.
      3. Tokenización basada en secuencias de caracteres alfabéticos en español.
      4. Filtrado de palabras vacías (stopwords) en español.
      5. Reducción morfológica (Stemming) mediante SnowballStemmer para español.
    """

    def __init__(self):
        """Inicializa los recursos de NLTK (stopwords) y el stemmer para español."""
        try:
            self.stop_words = set(stopwords.words('spanish'))
        except LookupError:
            nltk.download('stopwords', quiet=True)
            self.stop_words = set(stopwords.words('spanish'))

        self.stemmer = SnowballStemmer('spanish')
        self.clean_pattern = re.compile(r'[^a-záéíóúüñ\s]')

    def process(self, text: str) -> List[str]:
        """
        Ejecuta la canalización completa de preprocesamiento sobre una cadena de texto.

        :param text: Cadena de texto de entrada en español.
        :return: Lista de tokens limpios procesados con stemming.
        """
        if not text or not isinstance(text, str):
            return []

        lowered_text = text.lower()

        cleaned_text = self.clean_pattern.sub(' ', lowered_text)

        tokens = cleaned_text.split()

        filtered_tokens = [token for token in tokens if token not in self.stop_words and len(token) > 1]

        stemmed_tokens = [self.stemmer.stem(token) for token in filtered_tokens]

        return stemmed_tokens

if __name__ == '__main__':
    sample_text = (
        "¡Hola a todos! La recuperación de información (RI) en 2026 es fundamental "
        "para los motores de búsqueda modernos como Google. Los algoritmos procesan millones de datos."
    )
    processor = TextProcessor()
    processed = processor.process(sample_text)
    print("Texto original:", sample_text)
    print("Tokens procesados:", processed)
