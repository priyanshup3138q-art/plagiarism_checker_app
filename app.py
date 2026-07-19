import os
from flask import Flask, render_template, request
from docx import Document
from pypdf import PdfReader
import nltk
from nltk.util import ngrams
import math

# Download NLTK data safely
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

app = Flask(__name__)

def extract_text_from_file(file):
    filename = file.filename.lower()
    if filename.endswith('.txt'):
        return file.read().decode('utf-8', errors='ignore')
    elif filename.endswith('.docx'):
        doc = Document(file)
        return "\n".join([para.text for para in doc.paragraphs])
    elif filename.endswith('.pdf'):
        pdf = PdfReader(file)
        text = ""
        for page in pdf.pages:
            content = page.extract_text()
            if content:
                text += content + "\n"
        return text
    return ""

def calculate_ai_percentage(text):
    tokens = nltk.word_tokenize(text.lower())
    if len(tokens) < 10:
        return 0.0
    
    # 1. Bigram Entropy Calculation (Pehle wala logic)
    bigrams = list(ngrams(tokens, 2))
    fdist = nltk.FreqDist(bigrams)
    
    total_bigrams = len(bigrams)
    entropy = 0
    for bg in fdist:
        p = fdist[bg] / total_bigrams
        entropy -= p * math.log2(p)
        
    # 2. NEW FACTOR: Lexical Diversity (Unique words ka ratio)
    # AI generated text me unique words ka ratio human se kam hota hai
    unique_words = len(set(tokens))
    total_words = len(tokens)
    lexical_diversity = unique_words / total_words
    
    # Base Score calculation based on Entropy
    # Pehle hum (4.5 - entropy) kar rahe the, ab standard scale ko thoda sensitive banate hain
    normalized_score = max(0, min(100, (4.8 - entropy) * 28)) 
    
    # Agar Lexical Diversity bohot low hai (words repeat ho rahe hain), toh AI ka chance badhao
    if lexical_diversity < 0.5:
        normalized_score += (0.5 - lexical_diversity) * 50
        
    ai_percent = round(normalized_score, 2)
    
    # Safety caps
    if ai_percent < 5: ai_percent = 0.0
    if ai_percent > 98: ai_percent = 97.8
    
    return min(ai_percent, 100.0) # Ensure 100% se upar na jaye
@app.route('/', methods=['GET', 'POST'])
def index():
    ai_result = None
    human_result = None
    raw_text = ""
    
    if request.method == 'POST':
        if 'file_upload' in request.files and request.files['file_upload'].filename != '':
            file = request.files['file_upload']
            raw_text = extract_text_from_file(file)
        else:
            raw_text = request.form.get('input_text', '')

        if raw_text.strip():
            ai_percent = calculate_ai_percentage(raw_text)
            ai_result = ai_percent
            human_result = round(100 - ai_percent, 2)
            
    return render_template('index.html', ai_result=ai_result, human_result=human_result, text_preview=raw_text[:500])

if __name__ == '__main__':
    app.run(debug=True)