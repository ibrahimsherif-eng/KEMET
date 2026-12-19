"""Orchestrate local processing, CPU detection and bounded reference retrieval."""
from PIL import Image

from heritage_ai.cv.analysis import annotated, describe, thumbnail
from heritage_ai.cv.inference import Recognizer
from heritage_ai.cv.interpretation import interpret
from heritage_ai.cv.similarity import nearest
from heritage_ai.nlp.visual_context import visual_explanation


def analyze_upload(image: Image.Image, recognizer: Recognizer) -> dict:
    analysis, enhanced = describe(image)
    # Preserve trained image distribution. Enhancement is inspectable, not fed blindly to YOLO.
    try:
        predictions = recognizer.predict(image)
        # A nearly featureless image has no useful structure to compare with artifact photos.
        # This is an evidence gate, not an identity or probability threshold.
        featureless = analysis["edge_density"] < 0.005 and analysis["contrast"] < 0.08
        similar = [] if featureless else nearest(image)
        result = interpret(predictions, similar, analysis)
        result["explanation"] = {language: visual_explanation(result, language)
                                 for language in ("ar", "en")}
        with annotated(image, predictions) as marked:
            result["stages"] = {"original": thumbnail(image),
                                "enhanced": thumbnail(enhanced),
                                "processed": thumbnail(marked)}
        return result
    finally:
        enhanced.close()
