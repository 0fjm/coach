import json
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from trainer.cli import main
from trainer.routes import RouteError, import_route


GPX = b"""<gpx xmlns="http://www.topografix.com/GPX/1/1" version="1.1">
<trk><name>Test ride</name><trkseg>
<trkpt lat="0" lon="0"><ele>20</ele></trkpt>
<trkpt lat="0" lon="0.1"><ele>30</ele></trkpt>
<trkpt lat="0" lon="0.2"><ele>40</ele></trkpt>
</trkseg></trk></gpx>"""


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_import_suggest_and_export(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("TRAINER_HOME", str(tmp_path))
    source = tmp_path / "input.gpx"
    source.write_bytes(GPX)
    assert main(["route", "import", str(source)]) == 0
    imported = json.loads(capsys.readouterr().out)
    assert main(["route", "import", str(source)]) == 0
    assert json.loads(capsys.readouterr().out)["id"] == imported["id"]

    params = StdioServerParameters(
        command=sys.executable,
        args=["-c", "from trainer.server import main; main()"],
        env={"TRAINER_HOME": str(tmp_path)},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listing = await session.call_tool("list_routes")
            summary = json.loads(listing.content[0].text)["routes"]
            assert summary == [imported]
            response = await session.call_tool("get_route", {"route_id": imported["id"]})
            assert json.loads(response.content[0].text) == imported
            criteria = {"target_minutes": 60, "moving_speed_kmh": 22, "start": [0, 0]}
            response = await session.call_tool("suggest_training_routes", criteria)
            candidate = json.loads(response.content[0].text)["candidates"][0]
            assert candidate["matches"]
            assert candidate["moving_minutes"] == pytest.approx(60.65, abs=0.1)
            assert candidate["ascent_m"] == 20
            response = await session.call_tool("suggest_training_routes", {**criteria, "paved_only": True})
            assert json.loads(response.content[0].text)["matching_count"] == 0

    destination = tmp_path / "output.gpx"
    assert main(["route", "export", imported["id"], str(destination)]) == 0
    assert destination.read_bytes() == GPX
    assert main(["route", "export", imported["id"], str(destination)]) == 1


@pytest.mark.parametrize("data", [
    b"<!DOCTYPE gpx [<!ENTITY x SYSTEM 'file:///does-not-exist'>]><gpx/>",
    b'<gpx><rte><rtept lat="91" lon="0"/></rte></gpx>',
    b"<gpx><trk>",
])
def test_invalid_gpx_is_rejected_before_storage(tmp_path, data):
    source = tmp_path / "input.gpx"
    source.write_bytes(data)
    store = tmp_path / "routes"
    with pytest.raises(RouteError):
        import_route(store, source)
    assert not store.exists()


def test_gapped_track_excludes_distance_between_segments(tmp_path):
    source = tmp_path / "input.gpx"
    source.write_bytes(b"""<gpx><trk>
    <trkseg><trkpt lat="0" lon="0"/><trkpt lat="0" lon="0.1"/></trkseg>
    <trkseg><trkpt lat="0" lon="1"/><trkpt lat="0" lon="1.1"/></trkseg>
    </trk></gpx>""")
    summary = import_route(tmp_path / "routes", source)
    assert summary["distance_km"] == pytest.approx(22.24, abs=0.01)
    assert summary["segment_gap_km"][0] > 90
    assert summary["ascent_m"] is None
