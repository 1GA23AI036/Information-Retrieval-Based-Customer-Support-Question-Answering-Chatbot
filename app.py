from flask import Flask, render_template, request, jsonify
import pandas as pd
import numpy as np
import os
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ============================================================
# FLASK APP
# ============================================================

app = Flask(__name__)


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FOLDER = os.path.join(BASE_DIR, "data")

SIMILARITY_THRESHOLD = 0.15


# ============================================================
# TEXT PREPROCESSING
# ============================================================

def preprocess_text(text):
    """
    Basic text preprocessing for Information Retrieval.

    Steps:
    1. Convert to lowercase
    2. Remove special characters
    3. Remove extra spaces
    """

    text = str(text).lower()

    text = re.sub(
        r"[^a-z0-9\s]",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    return text


# ============================================================
# FIND DATASET
# ============================================================

def find_dataset():

    if not os.path.exists(DATA_FOLDER):
        raise FileNotFoundError(
            "The data folder does not exist."
        )

    csv_files = [
        file
        for file in os.listdir(DATA_FOLDER)
        if file.lower().endswith(".csv")
    ]

    if not csv_files:
        raise FileNotFoundError(
            "No CSV dataset found inside the data folder."
        )

    dataset_path = os.path.join(
        DATA_FOLDER,
        csv_files[0]
    )

    print()
    print("=" * 60)
    print("DATASET FOUND")
    print("=" * 60)
    print("File:", csv_files[0])

    return dataset_path


# ============================================================
# FIND QUESTION COLUMN
# ============================================================

def find_question_column(columns):

    possible_names = [
        "question",
        "questions",
        "query",
        "queries",
        "user_question",
        "customer_question",
        "faq_question",
        "Question",
        "Questions",
        "Query"
    ]

    # Exact match
    for name in possible_names:
        if name in columns:
            return name

    # Partial match
    for column in columns:

        column_lower = str(column).lower()

        if (
            "question" in column_lower
            or "query" in column_lower
        ):
            return column

    return None


# ============================================================
# FIND ANSWER COLUMN
# ============================================================

def find_answer_column(columns):

    possible_names = [
        "answer",
        "answers",
        "response",
        "responses",
        "reply",
        "replies",
        "customer_answer",
        "faq_answer",
        "Answer",
        "Answers",
        "Response"
    ]

    # Exact match
    for name in possible_names:
        if name in columns:
            return name

    # Partial match
    for column in columns:

        column_lower = str(column).lower()

        if (
            "answer" in column_lower
            or "response" in column_lower
            or "reply" in column_lower
        ):
            return column

    return None


# ============================================================
# LOAD DATASET
# ============================================================

def load_dataset():

    dataset_path = find_dataset()

    try:

        df = pd.read_csv(
            dataset_path,
            encoding="utf-8"
        )

    except UnicodeDecodeError:

        df = pd.read_csv(
            dataset_path,
            encoding="latin1"
        )

    print()
    print("Dataset columns:")
    print(list(df.columns))

    # --------------------------------------------------------
    # Find question and answer columns
    # --------------------------------------------------------

    question_column = find_question_column(
        df.columns
    )

    answer_column = find_answer_column(
        df.columns
    )

    if question_column is None:

        raise ValueError(
            "Could not find a question column.\n"
            f"Available columns: {list(df.columns)}"
        )

    if answer_column is None:

        raise ValueError(
            "Could not find an answer column.\n"
            f"Available columns: {list(df.columns)}"
        )

    print()
    print("Question column:", question_column)
    print("Answer column:", answer_column)

    # --------------------------------------------------------
    # Keep only required columns
    # --------------------------------------------------------

    data = df[
        [
            question_column,
            answer_column
        ]
    ].copy()

    data.columns = [
        "question",
        "answer"
    ]

    # Remove empty values
    data = data.dropna(
        subset=[
            "question",
            "answer"
        ]
    )

    # Convert to strings
    data["question"] = data[
        "question"
    ].astype(str)

    data["answer"] = data[
        "answer"
    ].astype(str)

    # Remove duplicates
    data = data.drop_duplicates(
        subset=["question"]
    )

    # Reset index
    data = data.reset_index(
        drop=True
    )

    if len(data) == 0:

        raise ValueError(
            "The dataset contains no valid "
            "question-answer pairs."
        )

    print()
    print(
        f"Loaded {len(data)} "
        "question-answer pairs."
    )

    return data


# ============================================================
# LOAD DATA
# ============================================================

faq_data = load_dataset()


questions = faq_data[
    "question"
].tolist()


answers = faq_data[
    "answer"
].tolist()


# ============================================================
# PREPROCESS QUESTIONS
# ============================================================

processed_questions = [

    preprocess_text(question)

    for question in questions

]


# ============================================================
# TF-IDF MODEL
# ============================================================

print()
print("=" * 60)
print("BUILDING INFORMATION RETRIEVAL MODEL")
print("=" * 60)


vectorizer = TfidfVectorizer(

    stop_words="english",

    ngram_range=(1, 2),

    sublinear_tf=True

)


question_vectors = vectorizer.fit_transform(
    processed_questions
)


print(
    "TF-IDF matrix shape:",
    question_vectors.shape
)


# ============================================================
# INFORMATION RETRIEVAL
# ============================================================

def find_best_answer(user_question):

    if not user_question.strip():

        return {
            "answer": "Please enter a question.",
            "similarity": 0,
            "matched_question": None
        }

    # --------------------------------------------------------
    # Preprocess user query
    # --------------------------------------------------------

    processed_query = preprocess_text(
        user_question
    )

    # --------------------------------------------------------
    # Convert query into TF-IDF vector
    # --------------------------------------------------------

    query_vector = vectorizer.transform(
        [processed_query]
    )

    # --------------------------------------------------------
    # Calculate cosine similarity
    # --------------------------------------------------------

    similarity_scores = cosine_similarity(
        query_vector,
        question_vectors
    ).flatten()

    # --------------------------------------------------------
    # Find best match
    # --------------------------------------------------------

    best_index = int(
        np.argmax(similarity_scores)
    )

    best_score = float(
        similarity_scores[best_index]
    )

    matched_question = questions[
        best_index
    ]

    matched_answer = answers[
        best_index
    ]

    # --------------------------------------------------------
    # Print retrieval information
    # --------------------------------------------------------

    print()
    print("-" * 60)

    print(
        "USER:",
        user_question
    )

    print(
        "BEST MATCH:",
        matched_question
    )

    print(
        "SIMILARITY:",
        round(best_score, 4)
    )

    print("-" * 60)

    # --------------------------------------------------------
    # Confidence threshold
    # --------------------------------------------------------

    if best_score < SIMILARITY_THRESHOLD:

        return {
            "answer": (
                "I'm sorry, I couldn't find a "
                "relevant answer in my knowledge base. "
                "Please try asking about topics covered "
                "in the customer support dataset."
            ),
            "similarity": round(
                best_score,
                4
            ),
            "matched_question": None
        }

    # --------------------------------------------------------
    # Return retrieved answer
    # --------------------------------------------------------

    return {
        "answer": matched_answer,
        "similarity": round(
            best_score,
            4
        ),
        "matched_question": matched_question
    }


# ============================================================
# HOME PAGE
# ============================================================

@app.route("/")
def home():

    return render_template(
        "index.html",
        total_questions=len(faq_data)
    )


# ============================================================
# ASK API
# ============================================================

@app.route(
    "/ask",
    methods=["POST"]
)
def ask():

    try:

        request_data = request.get_json()

        if not request_data:

            return jsonify({
                "error": "No request data received."
            }), 400

        user_question = request_data.get(
            "question",
            ""
        )

        result = find_best_answer(
            user_question
        )

        return jsonify(result)

    except Exception as error:

        print(
            "ERROR:",
            str(error)
        )

        return jsonify({
            "error": "Something went wrong."
        }), 500


# ============================================================
# RUN SERVER
# ============================================================

if __name__ == "__main__":

    print()
    print("=" * 60)
    print("          IR-BASED Q&A CHATBOT")
    print("=" * 60)

    print(
        f"Knowledge Base: {len(faq_data)} entries"
    )

    print(
        "Retrieval: TF-IDF + Cosine Similarity"
    )

    print(
        "Similarity Threshold:",
        SIMILARITY_THRESHOLD
    )

    print()
    print(
        "Open: http://127.0.0.1:5000"
    )

    print("=" * 60)
    print()

    app.run(
        debug=True
    )