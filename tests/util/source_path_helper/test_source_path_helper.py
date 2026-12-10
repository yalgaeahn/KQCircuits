# This code is part of KQCircuits
# Copyright (C) 2021 IQM Finland Oy
#
# This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public
# License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later
# version.
#
# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along with this program. If not, see
# https://www.gnu.org/licenses/gpl-3.0.html.
#
# The software distribution should follow IQM trademark policy for open-source software
# (meetiqm.com/iqm-open-source-trademark-policy). IQM welcomes contributions to the code.
# Please see our contribution agreements for individuals (meetiqm.com/iqm-individual-contributor-license-agreement)
# and organizations (meetiqm.com/iqm-organization-contributor-license-agreement).

import os
from pathlib import Path

from kqcircuits.util.source_path_helper import get_extra_source_paths, get_scdevice_source_paths, get_source_paths, resolve_module_path


def test_get_extra_source_paths_returns_empty_without_environment(monkeypatch):
    monkeypatch.delenv("KQC_EXTRA_SRC_PATHS", raising=False)
    assert get_extra_source_paths() == []


def test_get_extra_source_paths_parses_multiple_directories(monkeypatch, tmp_path):
    first = tmp_path / "scdevice_pcells"
    second = tmp_path / "more_pcells"
    first.mkdir()
    second.mkdir()

    monkeypatch.setenv("KQC_EXTRA_SRC_PATHS", os.pathsep.join((str(first), str(second))))

    assert get_extra_source_paths() == [first.resolve(), second.resolve()]


def test_get_scdevice_source_paths_detects_sibling_package(tmp_path):
    kqcircuits_source_root = _create_scdevice_layout(tmp_path)

    assert get_scdevice_source_paths(kqcircuits_source_root) == [(tmp_path / "scdevice_pcells").resolve()]


def test_get_scdevice_source_paths_returns_empty_without_sibling_package(tmp_path):
    kqcircuits_source_root = _create_kqcircuits_source_root(tmp_path)

    assert get_scdevice_source_paths(kqcircuits_source_root) == []


def test_get_source_paths_appends_auto_detected_scdevice_root_without_env(tmp_path):
    kqcircuits_source_root = _create_scdevice_layout(tmp_path)

    assert get_source_paths(kqcircuits_source_root, raw_value="") == [
        kqcircuits_source_root.resolve(),
        (tmp_path / "scdevice_pcells").resolve(),
    ]


def test_get_source_paths_dedupes_env_and_auto_detected_scdevice_root(tmp_path):
    kqcircuits_source_root = _create_scdevice_layout(tmp_path)
    scdevice_source_root = (tmp_path / "scdevice_pcells").resolve()

    assert get_source_paths(kqcircuits_source_root, raw_value=str(scdevice_source_root)) == [
        kqcircuits_source_root.resolve(),
        scdevice_source_root,
    ]


def test_resolve_module_path_accepts_registered_relative_paths():
    source_paths = [
        Path("/tmp/kqcircuits"),
        Path("/tmp/scdevice_pcells"),
    ]

    assert resolve_module_path("kqcircuits/chips/demo.py", source_paths) == "kqcircuits.chips.demo"
    assert resolve_module_path("scdevice_pcells/chips/sqnl_launchers.py", source_paths) == (
        "scdevice_pcells.chips.sqnl_launchers"
    )


def test_resolve_module_path_accepts_absolute_paths(tmp_path):
    package_root = tmp_path / "scdevice_pcells"
    module_path = package_root / "qubits" / "double_pads_sqnl.py"
    module_path.parent.mkdir(parents=True)
    module_path.touch()

    assert resolve_module_path(str(module_path), [package_root]) == "scdevice_pcells.qubits.double_pads_sqnl"


def _create_scdevice_layout(tmp_path):
    package_root = (tmp_path / "scdevice_pcells").resolve()
    package_root.mkdir()
    return _create_kqcircuits_source_root(tmp_path)


def _create_kqcircuits_source_root(tmp_path):
    kqcircuits_source_root = tmp_path / "KQCircuits" / "klayout_package" / "python" / "kqcircuits"
    kqcircuits_source_root.mkdir(parents=True, exist_ok=True)
    return kqcircuits_source_root.resolve()


def test_project_packages_are_discovered_without_output_folders(tmp_path):
    primary = _create_kqcircuits_source_root(tmp_path)
    projects = tmp_path / 'projects'
    projects.mkdir()
    (projects / '__init__.py').touch()
    for name in ('coursework_sqnl', 'another_project'):
        project = projects / name
        project.mkdir()
        (project / '__init__.py').touch()
    (projects / 'simulation_outputs').mkdir()
    assert get_scdevice_source_paths(primary) == [
        projects / 'another_project', projects / 'coursework_sqnl'
    ]


def test_nested_project_paths_keep_the_full_package_name(tmp_path):
    projects = tmp_path / 'projects'
    projects.mkdir()
    (projects / '__init__.py').touch()
    for name in ('coursework_sqnl', 'another_project'):
        source = projects / name
        source.mkdir()
        (source / '__init__.py').touch()
        module = source / 'chips' / 'chip.py'
        module.parent.mkdir()
        module.touch()
        expected = f'projects.{name}.chips.chip'
        assert resolve_module_path(module, [source]) == expected
        assert resolve_module_path(f'projects/{name}/chips/chip.py', [source]) == expected


def test_nested_project_adds_repository_to_import_path(tmp_path, monkeypatch):
    from kqcircuits.util.source_path_helper import ensure_source_path_parents_on_sys_path
    import sys

    projects = tmp_path / 'projects'
    source = projects / 'coursework_sqnl'
    source.mkdir(parents=True)
    (projects / '__init__.py').touch()
    (source / '__init__.py').touch()
    monkeypatch.setattr(sys, 'path', [])
    ensure_source_path_parents_on_sys_path([source])
    assert sys.path == [str(tmp_path)]


def test_src_layout_packages_are_discovered_and_resolved(tmp_path, monkeypatch):
    from kqcircuits.util.source_path_helper import ensure_source_path_parents_on_sys_path
    import sys

    primary = _create_kqcircuits_source_root(tmp_path)
    src_root = tmp_path / "src"
    package = src_root / "modular_squad"
    module = package / "chips" / "chip_v1.py"
    module.parent.mkdir(parents=True)
    (package / "__init__.py").touch()
    module.touch()
    (src_root / "not_a_package").mkdir()

    assert get_scdevice_source_paths(primary) == [package.resolve()]
    assert resolve_module_path(module, [package]) == "modular_squad.chips.chip_v1"
    assert resolve_module_path("src/modular_squad/chips/chip_v1.py", [package]) == "modular_squad.chips.chip_v1"

    monkeypatch.setattr(sys, "path", [])
    ensure_source_path_parents_on_sys_path([package])
    assert sys.path == [str(src_root.resolve())]
