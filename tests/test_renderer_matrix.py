"""Visual renderer coverage across the complete scenario matrix."""

from pathlib import Path

import pytest
from PIL import Image

from pipeforge.generator.factory import build_scenario
from pipeforge.models import FaultType, TopologyType
from pipeforge.renderer.incident_board import render_incident_board


@pytest.mark.parametrize("fault_type", list(FaultType))
@pytest.mark.parametrize("topology", list(TopologyType))
def test_renderer_generates_readable_board_for_scenario_matrix(
    tmp_path: Path,
    fault_type: FaultType,
    topology: TopologyType,
) -> None:
    scenario = build_scenario(
        seed=4201,
        fault_type=fault_type,
        topology=topology,
    )
    output = render_incident_board(
        scenario,
        tmp_path / f"{fault_type.value}_{topology.value}.png",
    )

    assert output.exists()
    with Image.open(output) as image:
        assert image.format == "PNG"
        assert image.width >= 3000
        assert image.height >= 1800
