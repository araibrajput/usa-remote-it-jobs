from app.scoring import classify, score

def test_classify_ai_role():
    category, skills = classify("Senior Generative AI Engineer", "Build RAG and Python services")
    assert category == "AI & Machine Learning"
    assert "python" in skills
    assert "rag" in skills

def test_score_is_bounded():
    value, priority = score(None, "Fully remote USA", ["python"], "https://apply.example", "$100k", "Example")
    assert 0 <= value <= 100
    assert priority in {"Excellent", "High", "Medium", "Low"}
