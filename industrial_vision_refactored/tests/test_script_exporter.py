from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np
from fastapi.testclient import TestClient

from backend.main import app
from backend.models.workflow import WorkflowRequest
from backend.services.script_exporter import generate_algorithm_script


client = TestClient(app)


def make_workflow() -> WorkflowRequest:
    return WorkflowRequest.model_validate(
        {
            "nodes": [
                {"id": "n1", "type": "ReadImage", "params": {"image_path": "ignored.png"}},
                {"id": "n2", "type": "ColorConvert", "params": {"mode": "GRAY"}},
                {"id": "n3", "type": "GaussianBlur", "params": {"ksize": 5, "sigma": 0}},
                {"id": "n4", "type": "Canny", "params": {"threshold1": 20, "threshold2": 80}},
            ],
            "edges": [
                {"source": "n1", "target": "n2"},
                {"source": "n2", "target": "n3"},
                {"source": "n3", "target": "n4"},
            ],
        }
    )


def test_exported_script_is_plain_algorithm_and_runs(tmp_path: Path) -> None:
    source = generate_algorithm_script(make_workflow())
    assert "def run_algorithm(input_image):" in source
    assert "WORKFLOW" not in source
    assert "topological_sort" not in source
    assert "OPERATORS" not in source
    assert '"nodes"' not in source
    assert '"edges"' not in source

    script = tmp_path / "vision_algorithm.py"
    script.write_text(source, encoding="utf-8")
    input_path = tmp_path / "input.png"
    output_path = tmp_path / "result.png"
    image = np.zeros((80, 120, 3), dtype=np.uint8)
    cv2.rectangle(image, (20, 20), (90, 60), (255, 255, 255), -1)
    assert cv2.imwrite(str(input_path), image)

    subprocess.run(
        [sys.executable, str(script), "--input", str(input_path), "--output", str(output_path)],
        check=True,
        cwd=tmp_path,
    )
    result = cv2.imread(str(output_path), cv2.IMREAD_UNCHANGED)
    assert result is not None
    assert result.shape == (80, 120)


def test_export_endpoint_uses_algorithm_filename() -> None:
    response = client.post("/api/export-script", json=make_workflow().model_dump())
    assert response.status_code == 200
    assert "vision_algorithm.py" in response.headers["content-disposition"]
    assert "def run_algorithm(input_image):" in response.text
