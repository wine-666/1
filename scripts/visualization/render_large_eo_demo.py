import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Sequence

import cadquery as cq
from PIL import Image, ImageDraw
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkLine, vtkPolyData
from vtkmodules.vtkIOImage import vtkPNGWriter
from vtkmodules.vtkRenderingCore import (
    vtkActor,
    vtkLight,
    vtkPolyDataMapper,
    vtkRenderer,
    vtkRenderWindow,
    vtkTextActor,
    vtkWindowToImageFilter,
)
import vtkmodules.vtkRenderingOpenGL2  # noqa: F401


ROOT = Path(__file__).resolve().parents[2]
TASK_ROOT = ROOT / "tasks/large_earth_observation_stage_test"
DEFAULT_STATE = TASK_ROOT / "outputs/state/design_state.json"
DEFAULT_DEPLOYED = (
    TASK_ROOT / "outputs/cad/large_earth_observation_stage_design.step"
)
DEFAULT_STOWED = (
    TASK_ROOT / "outputs/cad/large_earth_observation_stage_design_stowed.step"
)
DEFAULT_OUTPUT = TASK_ROOT / "deliverables/demo_visualization_v1"


PALETTE = {
    "shell": (0.78, 0.58, 0.16),
    "structure": (0.34, 0.38, 0.43),
    "payload": (0.08, 0.10, 0.13),
    "power": (0.10, 0.38, 0.24),
    "avionics": (0.14, 0.42, 0.68),
    "adcs": (0.46, 0.24, 0.66),
    "thermal": (0.78, 0.82, 0.86),
    "propulsion": (0.66, 0.67, 0.70),
    "propulsion_hot": (0.24, 0.25, 0.27),
    "telecom": (0.66, 0.32, 0.13),
    "reflector": (0.82, 0.84, 0.80),
    "solar_panel": (0.10, 0.12, 0.16),
    "solar_cell": (0.025, 0.11, 0.28),
    "deployable": (0.52, 0.55, 0.58),
    "route_power": (0.91, 0.39, 0.08),
    "route_data": (0.05, 0.68, 0.78),
    "route_propellant": (0.70, 0.63, 0.47),
    "connector": (0.82, 0.70, 0.20),
    "default": (0.52, 0.56, 0.61),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def component_style(name: str, envelope: dict[str, Any]) -> dict[str, Any]:
    category = str(envelope.get("category", ""))
    material = str(envelope.get("material", ""))
    lowered = name.lower()
    palette_id = "default"
    metallic = 0.25
    roughness = 0.55
    opacity = 1.0
    if name == "outer_shell":
        palette_id = "shell"
        metallic = 0.35
        roughness = 0.48
    elif "solar_cell_blanket" in lowered:
        palette_id = "solar_cell"
        metallic = 0.12
        roughness = 0.28
    elif category == "solar_array":
        palette_id = "solar_panel"
        metallic = 0.25
        roughness = 0.42
    elif category == "deployable":
        palette_id = "deployable"
        metallic = 0.75
        roughness = 0.30
    elif category in {"propulsion_hot_structure"}:
        palette_id = "propulsion_hot"
        metallic = 0.88
        roughness = 0.24
    elif category in {"propulsion", "propellant_route"}:
        palette_id = (
            "route_propellant" if category == "propellant_route" else "propulsion"
        )
        metallic = 0.72
        roughness = 0.32
    elif category == "electrical_route":
        palette_id = "route_power"
        metallic = 0.18
        roughness = 0.45
    elif category == "data_route":
        palette_id = "route_data"
        metallic = 0.12
        roughness = 0.44
    elif category in {"connector", "route_support"}:
        palette_id = "connector" if category == "connector" else "structure"
    elif category in {"telecom", "telecom_antenna"}:
        palette_id = "reflector" if "reflector" in lowered else "telecom"
        metallic = 0.55 if palette_id == "telecom" else 0.22
        roughness = 0.34 if palette_id == "telecom" else 0.52
    elif category == "payload":
        palette_id = "payload"
        metallic = 0.15
        roughness = 0.32
    elif category in {"battery", "power"}:
        palette_id = "power"
    elif category in {"avionics", "cdh"}:
        palette_id = "avionics"
    elif category == "adcs":
        palette_id = "adcs"
    elif category == "thermal":
        palette_id = "thermal"
        metallic = 0.62
        roughness = 0.38
    elif category == "structure":
        palette_id = "structure"
        metallic = 0.58
        roughness = 0.38
    if "cfrp" in material.lower() and palette_id not in {"solar_cell", "reflector"}:
        roughness = max(roughness, 0.50)
        metallic = min(metallic, 0.24)
    return {
        "palette_id": palette_id,
        "color": PALETTE[palette_id],
        "metallic": metallic,
        "roughness": roughness,
        "opacity": opacity,
    }


def solid_polydata(solid: cq.Shape, tolerance: float = 1.2) -> vtkPolyData:
    vertices, triangles = solid.tessellate(tolerance, 0.18)
    points = vtkPoints()
    for point in vertices:
        points.InsertNextPoint(point.x, point.y, point.z)
    cells = vtkCellArray()
    for triangle in triangles:
        cells.InsertNextCell(3, triangle)
    polydata = vtkPolyData()
    polydata.SetPoints(points)
    polydata.SetPolys(cells)
    return polydata


def actor_for_solid(
    solid: cq.Shape,
    style: dict[str, Any],
    *,
    shell_opacity: float | None = None,
) -> vtkActor:
    mapper = vtkPolyDataMapper()
    mapper.SetInputData(solid_polydata(solid))
    actor = vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*style["color"])
    prop.SetOpacity(
        shell_opacity if shell_opacity is not None else style["opacity"]
    )
    prop.SetInterpolationToPhong()
    prop.SetAmbient(0.22)
    prop.SetDiffuse(0.72)
    prop.SetSpecular(0.18 + 0.42 * style["metallic"])
    prop.SetSpecularPower(8.0 + 70.0 * (1.0 - style["roughness"]))
    return actor


def line_actor(
    segments: list[tuple[tuple[float, float, float], tuple[float, float, float]]],
    color: tuple[float, float, float],
    width: float,
) -> vtkActor:
    points = vtkPoints()
    cells = vtkCellArray()
    for start, end in segments:
        first = points.InsertNextPoint(*start)
        second = points.InsertNextPoint(*end)
        line = vtkLine()
        line.GetPointIds().SetId(0, first)
        line.GetPointIds().SetId(1, second)
        cells.InsertNextCell(line)
    polydata = vtkPolyData()
    polydata.SetPoints(points)
    polydata.SetLines(cells)
    mapper = vtkPolyDataMapper()
    mapper.SetInputData(polydata)
    actor = vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*color)
    actor.GetProperty().SetLineWidth(width)
    return actor


def solar_grid_actors(solid: cq.Shape) -> list[vtkActor]:
    bounds = solid.BoundingBox()
    lengths = [bounds.xlen, bounds.ylen, bounds.zlen]
    thin_axis = min(range(3), key=lengths.__getitem__)
    surface_axes = [axis for axis in range(3) if axis != thin_axis]
    axis_bounds = [
        (bounds.xmin, bounds.xmax),
        (bounds.ymin, bounds.ymax),
        (bounds.zmin, bounds.zmax),
    ]
    first_axis, second_axis = surface_axes
    first_min, first_max = axis_bounds[first_axis]
    second_min, second_max = axis_bounds[second_axis]
    first_count = max(4, min(18, round((first_max - first_min) / 120.0)))
    second_count = max(4, min(14, round((second_max - second_min) / 95.0)))
    faces = [axis_bounds[thin_axis][0] - 0.7, axis_bounds[thin_axis][1] + 0.7]
    cell_segments = []
    busbar_segments = []

    def point(first: float, second: float, face: float) -> tuple[float, float, float]:
        values = [0.0, 0.0, 0.0]
        values[first_axis] = first
        values[second_axis] = second
        values[thin_axis] = face
        return tuple(values)

    for face in faces:
        for index in range(first_count + 1):
            value = first_min + (first_max - first_min) * index / first_count
            target = busbar_segments if index % 4 == 0 else cell_segments
            target.append(
                (point(value, second_min, face), point(value, second_max, face))
            )
        for index in range(second_count + 1):
            value = second_min + (second_max - second_min) * index / second_count
            cell_segments.append(
                (point(first_min, value, face), point(first_max, value, face))
            )
    return [
        line_actor(cell_segments, (0.20, 0.42, 0.68), 1.0),
        line_actor(busbar_segments, (0.78, 0.66, 0.24), 1.8),
    ]


def load_model(
    step_path: Path,
    component_entries: list[tuple[str, dict[str, Any]]],
) -> list[dict[str, Any]]:
    solids = cq.importers.importStep(str(step_path)).val().Solids()
    if len(solids) != len(component_entries):
        raise ValueError(
            f"STEP/component count mismatch for {step_path}: "
            f"{len(solids)} solids versus {len(component_entries)} components"
        )
    return [
        {
            "name": name,
            "solid": solid,
            "envelope": envelope,
            "style": component_style(name, envelope),
        }
        for (name, envelope), solid in zip(component_entries, solids)
    ]


def stowed_component_entries(
    component_names: list[str],
    envelopes: dict[str, dict[str, Any]],
) -> list[tuple[str, dict[str, Any]]]:
    solar_start = component_names.index("left_deployed_solar_panel")
    entries = [(name, envelopes[name]) for name in component_names[:solar_start]]
    suffixes = ("", "_r1_c2", "_r2_c1", "_r2_c2")
    for side in ("left", "right"):
        hinge_template = envelopes[f"{side}_solar_fold_hinge_r1_c1"]
        for segment_index, suffix in enumerate(suffixes, start=1):
            panel_name = f"{side}_deployed_solar_panel{suffix}"
            blanket_name = f"{side}_solar_cell_blanket{suffix}"
            entries.extend(
                [
                    (f"{side}_stowed_solar_panel_{segment_index}", envelopes[panel_name]),
                    (
                        f"{side}_stowed_solar_cell_blanket_{segment_index}",
                        envelopes[blanket_name],
                    ),
                    (
                        f"{side}_stowed_fold_hinge_{segment_index}",
                        hinge_template,
                    ),
                ]
            )
        for suffix in (
            "solar_array_hinge",
            "solar_array_drive",
            "solar_root_hinge_pin",
            "solar_root_bracket_lower",
            "solar_root_bracket_upper",
            "solar_hold_down_release_lower",
            "solar_hold_down_release_upper",
        ):
            name = f"{side}_{suffix}"
            entries.append((name, envelopes[name]))
    return entries


def model_bounds(components: list[dict[str, Any]]) -> tuple[float, ...]:
    boxes = [item["solid"].BoundingBox() for item in components]
    return (
        min(box.xmin for box in boxes),
        max(box.xmax for box in boxes),
        min(box.ymin for box in boxes),
        max(box.ymax for box in boxes),
        min(box.zmin for box in boxes),
        max(box.zmax for box in boxes),
    )


def scene_actors(
    components: list[dict[str, Any]], *, cutaway: bool
) -> list[vtkActor]:
    actors = []
    for item in components:
        shell_opacity = 0.16 if cutaway and item["name"] == "outer_shell" else None
        actor = actor_for_solid(
            item["solid"], item["style"], shell_opacity=shell_opacity
        )
        actors.append(actor)
        if "solar_cell_blanket" in item["name"]:
            actors.extend(solar_grid_actors(item["solid"]))
    return actors


def configure_lights(renderer: vtkRenderer, scale: float) -> None:
    for position, intensity, color in (
        ((1.2 * scale, -1.6 * scale, 1.4 * scale), 0.95, (1.0, 0.94, 0.82)),
        ((-1.0 * scale, -0.4 * scale, 0.5 * scale), 0.55, (0.52, 0.68, 1.0)),
        ((0.0, 1.4 * scale, -0.6 * scale), 0.35, (0.80, 0.86, 1.0)),
    ):
        light = vtkLight()
        light.SetPosition(*position)
        light.SetFocalPoint(0.0, 0.0, 0.0)
        light.SetIntensity(intensity)
        light.SetColor(*color)
        renderer.AddLight(light)


def add_text(renderer: vtkRenderer, title: str, subtitle: str) -> None:
    title_actor = vtkTextActor()
    title_actor.SetInput(title)
    title_actor.SetPosition(46, 995)
    title_actor.GetTextProperty().SetFontSize(30)
    title_actor.GetTextProperty().SetColor(0.92, 0.95, 1.0)
    title_actor.GetTextProperty().BoldOn()
    renderer.AddViewProp(title_actor)
    subtitle_actor = vtkTextActor()
    subtitle_actor.SetInput(subtitle)
    subtitle_actor.SetPosition(48, 958)
    subtitle_actor.GetTextProperty().SetFontSize(17)
    subtitle_actor.GetTextProperty().SetColor(0.58, 0.68, 0.82)
    renderer.AddViewProp(subtitle_actor)
    footer = vtkTextActor()
    footer.SetInput(
        "Presentation derivative of the frozen engineering STEP; geometry unchanged"
    )
    footer.SetPosition(48, 28)
    footer.GetTextProperty().SetFontSize(15)
    footer.GetTextProperty().SetColor(0.45, 0.52, 0.62)
    renderer.AddViewProp(footer)


def render_view(
    components: list[dict[str, Any]],
    output_path: Path,
    *,
    title: str,
    subtitle: str,
    camera_direction: tuple[float, float, float],
    focal_point: tuple[float, float, float] = (0.0, 0.0, 0.0),
    view_up: tuple[float, float, float] = (0.0, 0.0, 1.0),
    cutaway: bool = False,
    zoom: float = 1.0,
) -> None:
    bounds = model_bounds(components)
    span = max(
        bounds[1] - bounds[0], bounds[3] - bounds[2], bounds[5] - bounds[4]
    )
    magnitude = math.sqrt(sum(value * value for value in camera_direction))
    unit = tuple(value / magnitude for value in camera_direction)
    camera_distance = 1.75 * span
    camera_position = tuple(
        focal_point[index] + unit[index] * camera_distance for index in range(3)
    )
    renderer = vtkRenderer()
    renderer.SetBackground(0.012, 0.020, 0.045)
    renderer.SetBackground2(0.045, 0.075, 0.13)
    renderer.GradientBackgroundOn()
    for actor in scene_actors(components, cutaway=cutaway):
        renderer.AddActor(actor)
    configure_lights(renderer, span)
    camera = renderer.GetActiveCamera()
    camera.SetPosition(*camera_position)
    camera.SetFocalPoint(*focal_point)
    camera.SetViewUp(*view_up)
    renderer.ResetCameraClippingRange()
    camera.Zoom(zoom)
    add_text(renderer, title, subtitle)
    window = vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(1920, 1080)
    window.SetMultiSamples(0)
    window.AddRenderer(renderer)
    window.Render()
    capture = vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.SetScale(1)
    capture.ReadFrontBufferOff()
    capture.Update()
    writer = vtkPNGWriter()
    writer.SetFileName(str(output_path))
    writer.SetInputConnection(capture.GetOutputPort())
    writer.Write()
    window.Finalize()


def export_colored_step(
    components: list[dict[str, Any]], output_path: Path, assembly_name: str
) -> None:
    assembly = cq.Assembly(name=assembly_name)
    for item in components:
        red, green, blue = item["style"]["color"]
        assembly.add(
            item["solid"],
            name=item["name"],
            color=cq.Color(red, green, blue, 1.0),
        )
    assembly.save(str(output_path))


def contact_sheet(paths: list[Path], output_path: Path) -> None:
    thumbnails = []
    for path in paths:
        image = Image.open(path).convert("RGB")
        image.thumbnail((900, 506), Image.Resampling.LANCZOS)
        thumbnails.append((path.stem, image.copy()))
    canvas = Image.new("RGB", (1920, 2160), (7, 12, 24))
    draw = ImageDraw.Draw(canvas)
    for index, (label, image) in enumerate(thumbnails[:8]):
        column = index % 2
        row = index // 2
        x = 40 + column * 950
        y = 50 + row * 525
        canvas.paste(image, (x, y + 24))
        draw.text((x, y), label.replace("_", " ").title(), fill=(215, 225, 242))
    canvas.save(output_path, quality=95)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render a presentation derivative of the large Earth-observation STEP."
    )
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--deployed-step", type=Path, default=DEFAULT_DEPLOYED)
    parser.add_argument("--stowed-step", type=Path, default=DEFAULT_STOWED)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    state = json.loads(args.state.resolve().read_text(encoding="utf-8"))
    structure = state["structure"]
    component_names = list(structure["components"])
    envelopes = dict(structure["component_envelopes"])
    deployed_entries = [(name, envelopes[name]) for name in component_names]
    stowed_entries = stowed_component_entries(component_names, envelopes)
    deployed = load_model(args.deployed_step.resolve(), deployed_entries)
    stowed = load_model(args.stowed_step.resolve(), stowed_entries)
    deployed_colored = output_dir / "large_eo_demo_deployed_colored.step"
    stowed_colored = output_dir / "large_eo_demo_stowed_colored.step"
    export_colored_step(deployed, deployed_colored, "large_eo_demo_deployed")
    export_colored_step(stowed, stowed_colored, "large_eo_demo_stowed")

    views = [
        (
            deployed,
            "01_deployed_hero.png",
            "Large Earth-Observation Spacecraft",
            "Deployed 2x2 solar wings | 640 mm Ka-band reflector | 285.9 kg optimized wet mass",
            (1.15, -1.65, 0.80),
            (0.0, -80.0, 0.0),
            False,
            1.06,
        ),
        (
            deployed,
            "02_solar_array_front.png",
            "Solar Array Architecture",
            "Branched 2x2 topology | 6.25 m2 active area | procedural cell and busbar pattern",
            (0.0, -1.0, 0.05),
            (0.0, 0.0, 100.0),
            False,
            1.04,
        ),
        (
            deployed,
            "03_antenna_payload_view.png",
            "Payload and High-Rate Downlink",
            "Optical payload aperture and deployable Ka-band reflector assembly",
            (0.55, -1.25, 0.35),
            (130.0, -300.0, 220.0),
            False,
            1.55,
        ),
        (
            deployed,
            "04_internal_cutaway.png",
            "Internal Equipment Layout",
            "Presentation cutaway: battery, avionics, wheels, propulsion tank, decks, and routing",
            (1.0, -1.35, 0.55),
            (0.0, 0.0, -120.0),
            True,
            1.50,
        ),
        (
            stowed,
            "05_stowed_launch_configuration.png",
            "Launch Configuration",
            "Stowed solar wings, hold-down hardware, and parked reflector geometry",
            (1.0, -1.45, 0.70),
            (0.0, 0.0, 0.0),
            False,
            0.70,
        ),
        (
            stowed,
            "06_stowed_side_view.png",
            "Stowed Envelope Side View",
            "Non-authoritative visualization of the frozen stowed engineering STEP",
            (0.05, -1.0, 0.10),
            (0.0, 0.0, 0.0),
            False,
            0.68,
        ),
    ]
    rendered = []
    for (
        components,
        filename,
        title,
        subtitle,
        direction,
        focal_point,
        cutaway,
        zoom,
    ) in views:
        path = output_dir / filename
        render_view(
            components,
            path,
            title=title,
            subtitle=subtitle,
            camera_direction=direction,
            focal_point=focal_point,
            cutaway=cutaway,
            zoom=zoom,
        )
        rendered.append(path)
    sheet_path = output_dir / "00_visualization_contact_sheet.png"
    contact_sheet(rendered, sheet_path)
    readme_path = output_dir / "README.md"
    readme_path.write_text(
        """# Large Earth-Observation CAD Demonstration

This directory contains a presentation derivative of the frozen large Earth-observation engineering CAD. The source STEP geometry is unchanged.

## Deliverables

- `00_visualization_contact_sheet.png`: overview of all six demonstration views.
- `01_deployed_hero.png` through `06_stowed_side_view.png`: 1920 x 1080 renders.
- `large_eo_demo_deployed_colored.step`: colored deployed assembly with 97 solids.
- `large_eo_demo_stowed_colored.step`: colored stowed assembly with 99 solids.
- `visualization_manifest.json`: source and output SHA-256 evidence.

## Color Intent

Gold identifies the external shell, dark blue identifies solar cells, gray identifies primary structure and mechanisms, off-white identifies the Ka-band reflector, and subsystem colors distinguish internal equipment in the cutaway. Solar-cell and busbar lines are procedural render overlays.

## Authority Boundary

These colors, line patterns, lighting, transparency, and camera views are presentation metadata only. They do not change dimensions, mass properties, materials, interfaces, analyses, gates, or manufacturing authority. The stowed STEP contains two additional folded-hinge solids because the CAD generator models one hinge for each of four stacked panels on each side.
""",
        encoding="utf-8",
    )
    manifest = {
        "schema_version": 1,
        "status": "completed",
        "authority": "presentation_derivative_only",
        "engineering_geometry_changed": False,
        "source": {
            "state": str(args.state.resolve()),
            "state_sha256": sha256(args.state.resolve()),
            "deployed_step": str(args.deployed_step.resolve()),
            "deployed_step_sha256": sha256(args.deployed_step.resolve()),
            "stowed_step": str(args.stowed_step.resolve()),
            "stowed_step_sha256": sha256(args.stowed_step.resolve()),
        },
        "component_count": {
            "deployed": len(deployed_entries),
            "stowed": len(stowed_entries),
        },
        "palette": {key: list(value) for key, value in PALETTE.items()},
        "outputs": [
            {
                "path": str(path),
                "size_bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
            for path in [
                deployed_colored,
                stowed_colored,
                readme_path,
                sheet_path,
                *rendered,
            ]
        ],
        "limitations": [
            "STEP geometry is unchanged; colors and procedural solar-cell grids are presentation metadata.",
            "Bitmap textures are represented in PNG renders and are not embedded in STEP.",
            "The cutaway uses shell transparency and is not a manufacturing section definition.",
            "Lighting and surface roughness are illustrative rather than measured optical properties.",
        ],
    }
    manifest_path = output_dir / "visualization_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "status": manifest["status"],
                "output_dir": str(output_dir),
                "component_count": manifest["component_count"],
                "render_count": len(rendered),
                "manifest": str(manifest_path),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
