
import re


def clean_text(text):

    # Replace multiple spaces with one space
    text = re.sub(r"\s+", " ", text)

    # Remove spaces at the beginning and end
    text = text.strip()

    return text
