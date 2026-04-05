#!/usr/bin/env python3
"""Convert ROS1 bag (.bag) to ROS2 bag using rosbags-convert.

This script is a practical wrapper around rosbags-convert to provide
consistent argument checks, overwrite protection, and clearer diagnostics.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


class ConversionError(RuntimeError):
    """Raised when conversion cannot be completed."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a ROS1 .bag file into a ROS2 bag directory."
    )
    parser.add_argument("input_bag", type=Path, help="Path to ROS1 bag file (.bag)")
    parser.add_argument(
        "output_bag",
        type=Path,
        nargs="?",
        default=None,
        help="Output ROS2 bag directory (default: <input_stem>_ros2_bag next to input)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite output directory if it already exists",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the conversion command without executing it",
    )
    return parser.parse_args()


def resolve_output_path(input_bag: Path, output_bag: Path | None) -> Path:
    if output_bag is not None:
        return output_bag

    return input_bag.with_name(f"{input_bag.stem}_ros2_bag")


def validate_paths(input_bag: Path, output_bag: Path, force: bool) -> tuple[Path, Path]:
    input_bag = input_bag.expanduser().resolve()
    output_bag = output_bag.expanduser().resolve()

    if not input_bag.exists() or not input_bag.is_file():
        raise ConversionError(f"Input bag not found or not a file: {input_bag}")

    if input_bag.suffix.lower() != ".bag":
        print(
            f"Warning: input file does not end with .bag: {input_bag}",
            file=sys.stderr,
        )

    if output_bag.exists():
        if not force:
            raise ConversionError(
                f"Output already exists: {output_bag}. Use --force to overwrite."
            )
        if output_bag.is_dir():
            shutil.rmtree(output_bag)
        else:
            output_bag.unlink()

    output_bag.parent.mkdir(parents=True, exist_ok=True)
    return input_bag, output_bag


def locate_converter() -> str:
    exe = shutil.which("rosbags-convert")
    if not exe:
        raise ConversionError(
            "Cannot find 'rosbags-convert'. Install it first: pip install rosbags"
        )
    return exe


def detect_command(exe: str, input_bag: Path, output_bag: Path) -> list[str]:
    """Build a compatible command line for different rosbags versions."""
    try:
        help_out = subprocess.run(
            [exe, "--help"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        ).stdout
    except subprocess.CalledProcessError:
        # Fallback to a common positional form if help command fails.
        return [exe, str(input_bag), "--dst", str(output_bag)]

    has_src_flag = "--src" in help_out
    has_dst_flag = "--dst" in help_out

    if has_src_flag and has_dst_flag:
        return [exe, "--src", str(input_bag), "--dst", str(output_bag)]

    if has_dst_flag:
        return [exe, str(input_bag), "--dst", str(output_bag)]

    # Old or unusual variants may use two positional arguments.
    return [exe, str(input_bag), str(output_bag)]


def run_conversion(cmd: list[str], dry_run: bool) -> None:
    print("Command:", " ".join(cmd))
    if dry_run:
        return

    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as exc:
        raise ConversionError(f"Conversion failed with exit code {exc.returncode}") from exc


def patch_metadata_for_humble(output_bag: Path, dry_run: bool) -> None:
    """Normalize metadata fields that break parsing on ROS2 Humble."""
    metadata_path = output_bag / "metadata.yaml"
    if not metadata_path.exists():
        return

    text = metadata_path.read_text(encoding="utf-8")
    fixed = text.replace("offered_qos_profiles: []", "offered_qos_profiles: ''")

    if fixed == text:
        return

    print("Applying ROS2 Humble compatibility fix to metadata.yaml")
    if dry_run:
        return
    metadata_path.write_text(fixed, encoding="utf-8")


def main() -> int:
    args = parse_args()

    try:
        output_bag = resolve_output_path(args.input_bag, args.output_bag)
        input_bag, output_bag = validate_paths(args.input_bag, output_bag, args.force)
        converter = locate_converter()
        cmd = detect_command(converter, input_bag, output_bag)
        run_conversion(cmd, args.dry_run)
        patch_metadata_for_humble(output_bag, args.dry_run)
    except ConversionError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Done. ROS2 bag written to: {output_bag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
