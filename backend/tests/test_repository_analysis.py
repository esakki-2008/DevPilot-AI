from app.services.repository_analysis import _line_findings

def test_repository_analysis_detects_high_risk_patterns_with_evidence():
    source = "eval(user_input)\nsubprocess.run(command, shell=True)\n"
    findings = _line_findings("src/unsafe.py", source)
    assert len(findings) == 2
    assert findings[0]["severity"] == "high"
    assert findings[0]["file"] == "src/unsafe.py"
    assert findings[0]["line"] == 1
    assert findings[1]["title"] == "Shell execution enabled"

def test_repository_analysis_ignores_comment_only_markers():
    findings = _line_findings("src/example.py", "# eval(user_input)\n")
    assert findings == []

def test_repository_analysis_detects_todo_markers():
    findings = _line_findings("src/example.py", "TODO: improve validation\n")
    assert findings[0]["category"] == "maintainability"
    assert findings[0]["line"] == 1
