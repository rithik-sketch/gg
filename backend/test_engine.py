from engine import analyze, validate_evidence


def test_empty_request_is_rejected_by_api_model_not_engine():
    assert isinstance(analyze(""), dict)


def test_food_delivery_classification():
    result = analyze("Build a food delivery application with restaurant listings, ordering and payment. Deliver ASAP.")
    texts = [r["text"].lower() for r in result["requirements"]]
    assert any("restaurant listings" in text for text in texts)
    assert any(r["status"] == "unclear" and r["evidence"] == "asap" for r in result["requirements"])
    assert any(r["status"] == "missing" for r in result["requirements"])


def test_vague_request_has_uncertainties():
    result = analyze("Build something attractive and user-friendly for my business.")
    assert len(result["ambiguities"]) >= 2
    assert all(a["severity"] in ("CRITICAL", "IMPORTANT", "LOW") for a in result["ambiguities"])


def test_fabricated_page_evidence_is_rejected():
    request = "Build a modern website with login and payment."
    item = {"text": "Build a five-page website", "status": "confirmed", "evidence": "modern website"}
    validated = validate_evidence(request, item)
    assert validated["status"] == "missing"
    assert validated["evidence"] == ""


def test_missing_does_not_need_evidence():
    item = {"text": "Deadline", "status": "missing", "evidence": "fake", "explanation": ""}
    validated = validate_evidence("Build a website", item)
    assert validated["evidence"] == ""
