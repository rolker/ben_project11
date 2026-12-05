"""Static checks of the installed launch and parameter files.

Run by CMake (ament_add_pytest_test) after colcon build, against the
install prefix it passes as BEN_PROJECT11_INSTALL_PREFIX. No ROS process
is started: launch descriptions are generated, not launched.

What is checked:
- the Python launch files load and declare a fixed list of arguments;
- every parameter file they name parses, each node block holding a
  ros__parameters mapping;
- every package a launch file names (package=, FindPackageShare,
  get_package_share_directory, imports) and every package a parameter file
  names (plugin: and plugin_lib_names entries) is declared in package.xml;
- the error-code settings of bt_task_navigator: error_code_names is in no
  parameter file, error_code_name_prefixes holds hover,
  legacy_error_code_params gives the old error_code_names for Nav2 older
  than 1.4 and nothing from 1.4 on, an unparsable version is an error,
  and both bt_task_navigator descriptions (the lifecycle node and the
  composable node) carry its result before the parameter file, so that
  a parameter file's own error_code_names wins (launch_ros passes the
  entries in order and the later one wins);
- lookup_table_size of planner_server: the shipped file keeps 55.0 (what
  Jazzy reads); lookup_table_size_is_limited is true from
  nav2_smac_planner 1.5 on and false before, an unparsable or unreadable
  version is an error; planner_server_params gives exactly the parameter
  file before 1.5 and the file followed by GridBased.lookup_table_size
  20.0 from 1.5 on, and both planner_server descriptions carry it (the
  override after the file, so that it wins);
- the RMW warning of ben_core_launch.py: rmw_warning gives a message for an
  unset RMW and for rmw_fastrtps_cpp and rmw_zenoh_cpp, and for
  rmw_cyclonedds_cpp with a CYCLONEDDS_URI that is unset, a file, not XML,
  or gives the active domain any interface but lo (lo and a LAN interface, lo
  only for another domain id, lo only in a comment, an interface by address);
  and none for rmw_cyclonedds_cpp with the sim's URI or another whose only
  interface for the active domain is lo (attributes in any order, a Domain id
  of any or the active one, a namespace, a comment beside it); the
  launch description runs it only when is_simulator is true (evaluated
  through a LaunchContext), so the real boat (is_simulator false) logs
  nothing;
- the sim's scripts (start_ben_sim.bash, ben_sim_env.bash) are installed
  to lib/ben_project11, parse (bash -n), and ben_sim_env.bash refuses to
  run unsourced and, sourced, sets the RMW and replaces an inherited
  CYCLONEDDS_URI with the sim's (loopback only, ParticipantIndex none),
  naming both; both scripts carry the same CYCLONEDDS_URI; both scripts set
  ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET and unset ROS_STATIC_PEERS, naming
  an inherited OFF, LOCALHOST or peer list, and not an unset, empty or
  SUBNET one;
- start_ben_sim.bash against a stub ros2: a missing package exits 2 before
  any launch; the launch gets RMW_IMPLEMENTATION=rmw_cyclonedds_cpp, the
  sim's CYCLONEDDS_URI, an inherited one replaced and named, and SUBNET
  with no static peers whatever was inherited; signals are
  forwarded to the launch (HUP as TERM) and its status returned; a signal
  during the package checks ends the script (130, 143, 129) with no launch;
  a signal held while the launch is being started (the script's own
  signal functions and launch block) is written to the marker file and
  forwarded by the held-signal line, and the job exits on the marker (130,
  143) without running launch; INT is forwarded as TERM while the job is
  still the script's bash and as INT once it has exec'ed; the marker
  directory is gone after every exit;
  the launch inherits INT and QUIT not ignored;
- the sim's CYCLONEDDS_URI parses, names lo with multicast as its one
  interface and sets ParticipantIndex none; ben_sim_env.bash stops the ros2
  daemon.

The ROS 1 launch files (launch/*.launch) are not checked: they are XML for
ROS 1, outside the launch/*.py set by their extension, and cannot run on
ROS 2.
"""

import ast
import os
import pathlib
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_share_directory
from launch import LaunchContext
from launch.actions import DeclareLaunchArgument, GroupAction, OpaqueFunction
from launch.launch_description_sources.python_launch_file_utilities import (
    load_python_launch_file_as_module,
)
from launch.utilities import perform_substitutions
from launch_ros.actions import LoadComposableNodes
from launch_ros.actions import Node as LaunchNode
from launch_ros.descriptions import ComposableNode, ParameterFile
from launch_ros.utilities import evaluate_parameters
import pytest
import yaml

PACKAGE = 'ben_project11'
PREFIX = pathlib.Path(os.environ['BEN_PROJECT11_INSTALL_PREFIX'])
SHARE = PREFIX / 'share' / PACKAGE

LAUNCH_ARGUMENTS = {
    'ben_core_launch.py': [
        'namespace', 'enable_bridge', 'tf_prefix', 'base_frame', 'map_frame',
        'odom_frame', 'is_simulator', 'launch_robot_state_publisher', 'params_file',
    ],
    'nav2_bringup_launch.py': [
        'namespace', 'use_namespace', 'use_sim_time', 'params_file', 'autostart',
        'use_composition', 'use_respawn', 'log_level',
    ],
    'navigation_launch.py': [
        'namespace', 'use_sim_time', 'params_file', 'autostart', 'use_composition',
        'container_name', 'use_respawn', 'log_level',
    ],
}
PARAMETER_FILES = {'nav2_params.yaml', 'ben.yaml', 'ben_sim.yaml'}

# plugin_lib_names entries (behaviour-tree plugin libraries) and their packages.
BT_LIBRARY_PACKAGES = {
    'marine_nav_behavior_tree_bt_plugins': 'marine_nav_behavior_tree',
}

# Python modules whose rosdep key is not their name.
IMPORT_PACKAGES = {
    'yaml': 'python3-yaml',
}

NAVIGATOR = 'bt_task_navigator'


@pytest.fixture(autouse=True)
def this_install_first(monkeypatch):
    # nav2_bringup_launch.py looks up this package's share directory when it
    # is loaded: make it find the install under test, not another copy.
    monkeypatch.setenv(
        'AMENT_PREFIX_PATH',
        os.pathsep.join([str(PREFIX), os.environ.get('AMENT_PREFIX_PATH', '')]))
    assert pathlib.Path(get_package_share_directory(PACKAGE)) == SHARE


def launch_path(name):
    return SHARE / 'launch' / name


def load(name):
    return load_python_launch_file_as_module(str(launch_path(name)))


def walk(entities):
    """Yield entities, those inside GroupActions and composable node descriptions."""
    for entity in entities:
        yield entity
        if isinstance(entity, GroupAction):
            yield from walk(entity.get_sub_entities())
        if isinstance(entity, LoadComposableNodes):
            yield from entity._LoadComposableNodes__composable_node_descriptions


def syntax_tree(name):
    return ast.parse(launch_path(name).read_text(), filename=name)


def yaml_files():
    return {name: yaml.safe_load((SHARE / 'config' / name).read_text())
            for name in sorted(PARAMETER_FILES)}


def all_keys_and_values(data):
    if isinstance(data, dict):
        for key, value in data.items():
            yield key, value
            yield from all_keys_and_values(value)
    elif isinstance(data, list):
        for item in data:
            yield from all_keys_and_values(item)


def declared_packages():
    root = ET.parse(SHARE / 'package.xml').getroot()
    return {e.text.strip() for e in root if e.tag in ('depend', 'exec_depend')}


def nav2_params():
    return yaml_files()['nav2_params.yaml'][NAVIGATOR]['ros__parameters']


# Launch files


def test_python_launch_files_are_the_checked_set():
    assert sorted(p.name for p in (SHARE / 'launch').glob('*.py')) == sorted(LAUNCH_ARGUMENTS)


@pytest.mark.parametrize('name', sorted(LAUNCH_ARGUMENTS))
def test_launch_file_loads_with_its_arguments(name):
    description = load(name).generate_launch_description()
    declared = [e.name for e in description.entities if isinstance(e, DeclareLaunchArgument)]
    assert declared == LAUNCH_ARGUMENTS[name]


# Parameter files


def test_launch_files_name_the_parameter_files():
    named = set()
    for name in LAUNCH_ARGUMENTS:
        for node in ast.walk(syntax_tree(name)):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and \
                    node.value.endswith('.yaml'):
                named.add(node.value)
    assert named == PARAMETER_FILES


@pytest.mark.parametrize('name', sorted(PARAMETER_FILES))
def test_parameter_file_parses_into_node_blocks(name):
    data = yaml.safe_load((SHARE / 'config' / name).read_text())
    assert isinstance(data, dict) and data, name

    def reaches_parameters(block, depth):
        if not isinstance(block, dict) or depth > 2:
            return False
        if 'ros__parameters' in block:
            return isinstance(block['ros__parameters'], dict)
        # An empty block reaches nothing (all() of nothing would be true).
        return bool(block) and \
            all(reaches_parameters(value, depth + 1) for value in block.values())

    for key, block in data.items():
        assert reaches_parameters(block, 0), f'{name}: {key}'


# Manifest


def packages_named_by_launch_files():
    named = set()
    stdlib = set(sys.stdlib_module_names)
    for name in LAUNCH_ARGUMENTS:
        for node in ast.walk(syntax_tree(name)):
            if isinstance(node, ast.Call):
                function = getattr(node.func, 'id', getattr(node.func, 'attr', None))
                if function in ('FindPackageShare', 'get_package_share_directory',
                                'installed_version') and \
                        node.args and isinstance(node.args[0], ast.Constant):
                    named.add(node.args[0].value)
                for keyword in node.keywords:
                    if keyword.arg == 'package' and isinstance(keyword.value, ast.Constant):
                        named.add(keyword.value.value)
            elif isinstance(node, ast.Import):
                named.update(alias.name.split('.')[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                named.add(node.module.split('.')[0])
    return {IMPORT_PACKAGES.get(n, n) for n in named if n not in stdlib}


def packages_named_by_parameter_files():
    named = set()
    for name, data in yaml_files().items():
        for key, value in all_keys_and_values(data):
            if key == 'plugin' and isinstance(value, str):
                named.add(value.split('::')[0])
            if key == 'plugin_lib_names':
                for library in value:
                    assert library in BT_LIBRARY_PACKAGES, \
                        f'{name}: add the package of {library} to BT_LIBRARY_PACKAGES'
                    named.add(BT_LIBRARY_PACKAGES[library])
    return named


def test_every_named_package_is_declared():
    named = packages_named_by_launch_files() | packages_named_by_parameter_files()
    assert {'nav2_bt_navigator', 'nav2_smac_planner', 's57_layer'} <= named
    missing = sorted(named - declared_packages() - {PACKAGE})
    assert not missing, f'not declared in package.xml: {missing}'


# Goal checker of controller_server


def test_goal_checker_path_length_tolerance():
    # Rolling's SimpleGoalChecker also requires the remaining plan to be shorter
    # than path_length_tolerance (default 1.0 m). The approach plans have poses
    # about 1.45 m apart, so with the default the goal is never reached and the
    # line never starts (ben_project11#36, mode B).
    params = yaml_files()['nav2_params.yaml']['controller_server']['ros__parameters']
    for checker in params['goal_checker_plugins']:
        block = params[checker]
        assert 'path_length_tolerance' in block, checker
        assert 1.45 <= block['path_length_tolerance'] <= block['xy_goal_tolerance'], checker


# Error codes of bt_task_navigator


def test_error_code_names_is_in_no_parameter_file():
    for name, data in yaml_files().items():
        assert 'error_code_names' not in [k for k, _ in all_keys_and_values(data)], name


def test_error_code_name_prefixes_hold_hover():
    assert 'hover' in nav2_params()['error_code_name_prefixes']


@pytest.mark.parametrize('version', ['1.3.0', '1.3.14', '1.3'])
def test_legacy_error_code_params_before_1_4(version):
    expected = [p + '_error_code' for p in nav2_params()['error_code_name_prefixes']]
    assert load('navigation_launch.py').legacy_error_code_params(version) == \
        [{'error_code_names': expected}]


@pytest.mark.parametrize('version', ['1.4.0', '1.4.2', '1.5.0', '2.0.0'])
def test_legacy_error_code_params_from_1_4(version):
    assert load('navigation_launch.py').legacy_error_code_params(version) == []


@pytest.mark.parametrize('version', ['', 'abc', '1', '1.4.0rc1', None])
def test_unparsable_version_is_an_error(version):
    with pytest.raises(RuntimeError, match='nav2_bt_navigator version'):
        load('navigation_launch.py').legacy_error_code_params(version)


def test_installed_nav2_version_is_read():
    module = load('navigation_launch.py')
    module.nav2_version_tuple(module.installed_nav2_bt_navigator_version())
    module.nav2_version_tuple(
        module.installed_nav2_smac_planner_version(), 'nav2_smac_planner')


def node_parameters(description, name):
    """Return {'LifecycleNode': parameters, 'ComposableNode': parameters} of a node name."""
    context = LaunchContext()
    found = {}
    for entity in walk(description.entities):
        if isinstance(entity, LaunchNode) and entity._Node__node_name == name:
            found.setdefault('LifecycleNode', []).append(entity._Node__parameters)
        elif isinstance(entity, ComposableNode) and \
                perform_substitutions(context, entity.node_name) == name:
            found.setdefault('ComposableNode', []).append(entity.parameters)
    assert sorted(found) == ['ComposableNode', 'LifecycleNode'], found
    assert all(len(descriptions) == 1 for descriptions in found.values()), found
    return {kind: descriptions[0] for kind, descriptions in found.items()}


@pytest.mark.parametrize('version', ['1.3.14', '1.5.0'])
def test_both_bt_task_navigators_get_the_legacy_parameters(version):
    module = load('navigation_launch.py')
    module.installed_nav2_bt_navigator_version = lambda: version
    expected = [dict(p) for p in module.legacy_error_code_params(version)]
    context = LaunchContext()

    description = module.generate_launch_description()
    for kind, parameters in node_parameters(description, NAVIGATOR).items():
        # The parameter file last, the helper's result (if any) before it.
        assert isinstance(parameters[-1], ParameterFile), kind
        before = [{key: list(value) for key, value in p.items()}
                  for p in evaluate_parameters(context, parameters[:-1])]
        assert before == expected, kind


# lookup_table_size of planner_server

PLANNER = 'planner_server'
HYBRID = 'nav2_smac_planner::SmacPlannerHybrid'


def test_shipped_lookup_table_size_stays_55_for_jazzy():
    block = yaml_files()['nav2_params.yaml'][PLANNER]['ros__parameters']
    assert block['planner_plugins'] == ['GridBased']
    assert block['GridBased']['plugin'] == HYBRID
    assert block['GridBased']['lookup_table_size'] == 55.0


@pytest.mark.parametrize('version', ['1.5.0', '1.5.2', '1.5.3', '1.6.0', '2.0.0'])
def test_lookup_table_size_is_limited_from_1_5(version):
    assert load('navigation_launch.py').lookup_table_size_is_limited(version) is True


@pytest.mark.parametrize('version', ['1.3.0', '1.3.14', '1.3', '1.4.0', '1.4.2'])
def test_lookup_table_size_is_not_limited_before_1_5(version):
    assert load('navigation_launch.py').lookup_table_size_is_limited(version) is False


@pytest.mark.parametrize('version', ['', 'abc', '1', '1.5.0rc1', None])
def test_unparsable_smac_planner_version_is_an_error(version):
    with pytest.raises(RuntimeError, match='nav2_smac_planner version'):
        load('navigation_launch.py').lookup_table_size_is_limited(version)


def test_unparsable_installed_smac_planner_version_stops_the_launch_file():
    module = load('navigation_launch.py')
    module.installed_nav2_smac_planner_version = lambda: 'abc'
    with pytest.raises(RuntimeError, match='nav2_smac_planner version'):
        module.generate_launch_description()


def test_unreadable_smac_planner_version_is_an_error(tmp_path):
    module = load('navigation_launch.py')

    def missing(package):
        raise LookupError(f'no {package}')
    module.get_package_share_directory = missing
    with pytest.raises(RuntimeError, match='cannot read the version of the installed '
                                           'nav2_smac_planner'):
        module.installed_nav2_smac_planner_version()

    (tmp_path / 'package.xml').write_text('<package><name>x</name></package>')
    module.get_package_share_directory = lambda package: str(tmp_path)
    with pytest.raises(RuntimeError, match='nav2_smac_planner package.xml has no <version>'):
        module.installed_nav2_smac_planner_version()


@pytest.mark.parametrize('version', ['1.3.14', '1.4.2'])
def test_planner_server_params_before_1_5_is_the_file_alone(version):
    configured_params = object()
    assert load('navigation_launch.py').planner_server_params(version, configured_params) \
        == [configured_params]
    [entry] = load('navigation_launch.py').planner_server_params(version, configured_params)
    assert entry is configured_params


@pytest.mark.parametrize('version', ['1.5.0', '1.5.3', '2.0.0'])
def test_planner_server_params_from_1_5_override_after_the_file(version):
    configured_params = object()
    entries = load('navigation_launch.py').planner_server_params(version, configured_params)
    assert entries[0] is configured_params
    assert entries[1:] == [{'GridBased.lookup_table_size': 20.0}]


def test_unparsable_smac_planner_version_stops_planner_server_params():
    with pytest.raises(RuntimeError, match='nav2_smac_planner version'):
        load('navigation_launch.py').planner_server_params('abc', object())


@pytest.mark.parametrize('version', ['1.3.14', '1.4.2', '1.5.0'])
def test_both_planner_servers_get_the_parameter_file_then_the_override(version):
    module = load('navigation_launch.py')
    module.installed_nav2_smac_planner_version = lambda: version
    expected = [{'GridBased.lookup_table_size': 20.0}] \
        if module.lookup_table_size_is_limited(version) else []
    context = LaunchContext()
    description = module.generate_launch_description()
    [controller] = node_parameters(description, 'controller_server')['LifecycleNode']
    for kind, parameters in node_parameters(description, PLANNER).items():
        # First a ParameterFile of the very RewrittenYaml every other node
        # gets (launch_ros copies the ParameterFile itself when it normalizes
        # the list, so the RewrittenYaml is what can be compared by
        # identity), then the override, if any: the later entry wins.
        assert isinstance(parameters[0], ParameterFile), kind
        [source] = parameters[0].param_file
        assert source is controller.param_file[0], kind
        assert type(source).__name__ == 'RewrittenYaml', kind
        assert list(evaluate_parameters(context, parameters[1:])) == expected, kind


# The sim's scripts (ben_project11#35)

SCRIPTS = ['start_ben_sim.bash', 'ben_sim_env.bash']


@pytest.mark.parametrize('name', SCRIPTS)
def test_script_is_installed_and_parses(name):
    path = PREFIX / 'lib' / PACKAGE / name
    assert path.is_file() and os.access(path, os.X_OK), path
    subprocess.run(['bash', '-n', str(path)], check=True)


def test_ben_sim_env_refuses_to_run_unsourced():
    path = PREFIX / 'lib' / PACKAGE / 'ben_sim_env.bash'
    result = subprocess.run(['bash', str(path)], capture_output=True, text=True)
    assert result.returncode == 1
    assert 'source this file' in result.stderr


SIM_URI = ('<CycloneDDS><Domain><General><Interfaces>'
           '<NetworkInterface name="lo" multicast="true"/></Interfaces></General>'
           '<Discovery><ParticipantIndex>none</ParticipantIndex></Discovery>'
           '</Domain></CycloneDDS>')


def test_both_scripts_carry_the_same_cyclonedds_uri():
    for name in SCRIPTS:
        text = (PREFIX / 'lib' / PACKAGE / name).read_text()
        assert SIM_URI in text, name


def test_sim_uri_keeps_cyclone_on_loopback_without_a_participant_cap():
    domain = ET.fromstring(SIM_URI).find('Domain')
    [interface] = domain.findall('General/Interfaces/NetworkInterface')
    assert interface.attrib == {'name': 'lo', 'multicast': 'true'}
    assert domain.find('Discovery/ParticipantIndex').text == 'none'


def test_ben_sim_env_stops_the_ros2_daemon(tmp_path):
    path = PREFIX / 'lib' / PACKAGE / 'ben_sim_env.bash'
    stub = tmp_path / 'ros2'
    stub.write_text(f'#!/bin/sh\necho "$*" >> "{tmp_path}/calls"\n')
    stub.chmod(0o755)
    environment = dict(os.environ, PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    subprocess.run(['bash', '-c', f'source "{path}"'], capture_output=True, text=True,
                   env=environment, check=True)
    assert (tmp_path / 'calls').read_text().splitlines() == ['daemon stop']


def test_ben_sim_env_sets_the_rmw_when_sourced(tmp_path):
    path = PREFIX / 'lib' / PACKAGE / 'ben_sim_env.bash'
    # A stub ros2 first on PATH: the daemon stop must not reach a real daemon.
    stub = tmp_path / 'ros2'
    stub.write_text('#!/bin/sh\nexit 0\n')
    stub.chmod(0o755)
    environment = dict(os.environ, PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
                       RMW_IMPLEMENTATION='rmw_fastrtps_cpp', CYCLONEDDS_URI='/stub/uri.xml')
    result = subprocess.run(
        ['bash', '-c', f'source "{path}" && echo "rmw=$RMW_IMPLEMENTATION" && '
                       'echo "uri=$CYCLONEDDS_URI"'],
        capture_output=True, text=True, env=environment, check=True)
    assert 'rmw=rmw_cyclonedds_cpp' in result.stdout
    assert f'uri={SIM_URI}' in result.stdout
    assert 'replacing inherited CYCLONEDDS_URI=/stub/uri.xml' in result.stderr
    assert 'replacing inherited RMW_IMPLEMENTATION=rmw_fastrtps_cpp' in result.stderr


# Inherited discovery settings: rmw_cyclonedds_cpp applies them before
# CYCLONEDDS_URI, and OFF or LOCALHOST break discovery with the sim's URI
# (ben_project11#36). Each script sets SUBNET and drops static peers, naming
# what it replaces. (range, peers, named range, named peers)
DISCOVERY_CASES = [
    (None, None, False, False),
    ('', '', False, False),
    ('SUBNET', None, False, False),
    ('OFF', None, True, False),
    ('LOCALHOST', '192.0.2.1;192.0.2.2', True, True),
    (None, '192.0.2.1', False, True),
]


def discovery_environment(environment, discovery_range, peers):
    environment = dict(environment)
    for name, value in (('ROS_AUTOMATIC_DISCOVERY_RANGE', discovery_range),
                        ('ROS_STATIC_PEERS', peers)):
        environment.pop(name, None)
        if value is not None:
            environment[name] = value
    return environment


def assert_discovery_named(stderr, discovery_range, peers, named_range, named_peers):
    # Named: the line with the inherited value. Not named: no such line at all,
    # whatever the value (an unset one has no value to look for).
    for prefix, value, named in (
            ('replacing inherited ROS_AUTOMATIC_DISCOVERY_RANGE=', discovery_range, named_range),
            ('unsetting inherited ROS_STATIC_PEERS=', peers, named_peers)):
        if named:
            assert f'{prefix}{value}' in stderr, stderr
        else:
            assert prefix not in stderr, stderr


@pytest.mark.parametrize('discovery_range, peers, named_range, named_peers', DISCOVERY_CASES)
def test_ben_sim_env_sets_the_discovery_range(tmp_path, discovery_range, peers,
                                              named_range, named_peers):
    path = PREFIX / 'lib' / PACKAGE / 'ben_sim_env.bash'
    stub = tmp_path / 'ros2'
    stub.write_text('#!/bin/sh\nexit 0\n')
    stub.chmod(0o755)
    environment = discovery_environment(
        dict(os.environ, PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}"),
        discovery_range, peers)
    result = subprocess.run(
        ['bash', '-c', f'source "{path}" && echo "range=$ROS_AUTOMATIC_DISCOVERY_RANGE" && '
                       'echo "peers=${ROS_STATIC_PEERS-unset}"'],
        capture_output=True, text=True, env=environment, check=True)
    assert 'range=SUBNET' in result.stdout
    assert 'peers=unset' in result.stdout
    assert_discovery_named(result.stderr, discovery_range, peers, named_range, named_peers)


# start_ben_sim.bash against a stub ros2 on PATH (ben_project11#35, #36): no
# ROS process starts. The stub launch records its environment and its
# ignored signals.

STUB_ROS2 = """#!/bin/bash
case "$1" in
  pkg)
    [ "$3" = "${STUB_MISSING:-}" ] && exit 1
    if [ -n "${STUB_PKG_WAITS:-}" ] && [ "$3" = rmw_cyclonedds_cpp ]; then
      # Hold the first package check until the test has sent its signal, so
      # the signal arrives before the launch.
      echo $$ > "$STUB_DIR/pkg_ready"
      for _ in $(seq 200); do
        [ -e "$STUB_DIR/pkg_go" ] && break
        sleep 0.05
      done
    fi
    echo "$STUB_DIR/prefix" ;;
  launch)
    grep SigIgn /proc/self/status > "$STUB_DIR/launch_sigign"
    echo "rmw=$RMW_IMPLEMENTATION" > "$STUB_DIR/launch_env"
    echo "uri=$CYCLONEDDS_URI" >> "$STUB_DIR/launch_env"
    echo "range=${ROS_AUTOMATIC_DISCOVERY_RANGE-unset}" >> "$STUB_DIR/launch_env"
    echo "peers=${ROS_STATIC_PEERS-unset}" >> "$STUB_DIR/launch_env"
    if [ -n "${STUB_LAUNCH_WAITS:-}" ]; then
      # Record the first signal and exit 7, as launch exits on its own.
      trap 'echo INT > "$STUB_DIR/launch_got"; exit 7' INT
      trap 'echo TERM > "$STUB_DIR/launch_got"; exit 7' TERM
      echo $$ > "$STUB_DIR/launch_ready"
      while :; do sleep 0.1; done
    fi
    exit "${STUB_LAUNCH_STATUS:-0}" ;;
esac
"""


def write_stub(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)


def stub_environment(tmp_path, **extra):
    bin_dir = tmp_path / 'bin'
    write_stub(bin_dir / 'ros2', STUB_ROS2)
    # The script's private marker directory goes in TMPDIR: see temp_dirs_left.
    (tmp_path / 'tmpdir').mkdir(exist_ok=True)
    environment = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                       STUB_DIR=str(tmp_path), TMPDIR=str(tmp_path / 'tmpdir'))
    for name in ('CYCLONEDDS_URI', 'ROS_AUTOMATIC_DISCOVERY_RANGE', 'ROS_STATIC_PEERS'):
        environment.pop(name, None)
    environment.update(extra)
    return environment


def start_ben_sim(environment):
    # SIGINT and SIGQUIT at their defaults, whatever the test runner set.
    def defaults():
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        signal.signal(signal.SIGQUIT, signal.SIG_DFL)
    return subprocess.Popen(
        ['bash', str(PREFIX / 'lib' / PACKAGE / 'start_ben_sim.bash')],
        env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, preexec_fn=defaults)


def temp_dirs_left(tmp_path):
    # What start_ben_sim.bash left of its marker directory: nothing, on every exit.
    return sorted(p.name for p in (tmp_path / 'tmpdir').iterdir())


def wait_for(path, timeout=10.0):
    deadline = time.monotonic() + timeout
    while not path.exists() or not path.read_text().strip():
        assert time.monotonic() < deadline, f'{path} not written'
        time.sleep(0.05)
    return path.read_text().strip()


@pytest.mark.parametrize('package', ['rmw_cyclonedds_cpp', 'marine_simulation'])
def test_start_ben_sim_needs_its_packages(tmp_path, package):
    process = start_ben_sim(stub_environment(tmp_path, STUB_MISSING=package))
    _, stderr = process.communicate(timeout=30)
    assert process.returncode == 2, stderr
    assert f'package {package} not found' in stderr
    assert not (tmp_path / 'launch_env').exists()
    assert temp_dirs_left(tmp_path) == []


@pytest.mark.parametrize('inherited', [None, '/stub/uri.xml'])
def test_start_ben_sim_runs_the_launch_on_cyclone(tmp_path, inherited):
    extra = {'RMW_IMPLEMENTATION': 'rmw_fastrtps_cpp'}
    if inherited:
        extra['CYCLONEDDS_URI'] = inherited
    process = start_ben_sim(stub_environment(tmp_path, **extra))
    stdout, stderr = process.communicate(timeout=30)
    assert process.returncode == 0, stdout + stderr
    lines = (tmp_path / 'launch_env').read_text().splitlines()
    assert lines == ['rmw=rmw_cyclonedds_cpp', f'uri={SIM_URI}',
                     'range=SUBNET', 'peers=unset']
    assert 'RMW_IMPLEMENTATION=rmw_cyclonedds_cpp (was rmw_fastrtps_cpp)' in stdout
    assert ('replacing inherited CYCLONEDDS_URI' in stderr) == bool(inherited)
    assert temp_dirs_left(tmp_path) == []


@pytest.mark.parametrize('discovery_range, peers, named_range, named_peers', DISCOVERY_CASES)
def test_start_ben_sim_sets_the_discovery_range(tmp_path, discovery_range, peers,
                                                named_range, named_peers):
    environment = discovery_environment(stub_environment(tmp_path), discovery_range, peers)
    process = start_ben_sim(environment)
    stdout, stderr = process.communicate(timeout=30)
    assert process.returncode == 0, stdout + stderr
    lines = (tmp_path / 'launch_env').read_text().splitlines()
    assert lines[2:] == ['range=SUBNET', 'peers=unset']
    assert_discovery_named(stderr, discovery_range, peers, named_range, named_peers)


def test_start_ben_sim_returns_the_launch_status(tmp_path):
    process = start_ben_sim(stub_environment(tmp_path, STUB_LAUNCH_STATUS='5'))
    _, stderr = process.communicate(timeout=30)
    assert process.returncode == 5, stderr


@pytest.mark.parametrize('signum, forwarded', [
    (signal.SIGINT, 'INT'), (signal.SIGTERM, 'TERM'), (signal.SIGHUP, 'TERM')])
def test_start_ben_sim_forwards_signals_to_the_launch(tmp_path, signum, forwarded):
    process = start_ben_sim(stub_environment(tmp_path, STUB_LAUNCH_WAITS='1'))
    wait_for(tmp_path / 'launch_ready')
    process.send_signal(signum)
    _, stderr = process.communicate(timeout=20)
    assert (tmp_path / 'launch_got').read_text().strip() == forwarded
    assert process.returncode == 7, stderr   # the launch's own status
    assert temp_dirs_left(tmp_path) == []


@pytest.mark.parametrize('signum, status', [
    (signal.SIGINT, 130), (signal.SIGTERM, 143), (signal.SIGHUP, 129)])
def test_start_ben_sim_ends_on_a_signal_before_the_launch(tmp_path, signum, status):
    process = start_ben_sim(stub_environment(tmp_path, STUB_PKG_WAITS='1'))
    wait_for(tmp_path / 'pkg_ready')
    process.send_signal(signum)
    # bash takes the signal now and runs its trap once the package check
    # returns, which the stub holds until this file exists.
    (tmp_path / 'pkg_go').write_text('go\n')
    _, stderr = process.communicate(timeout=20)
    assert process.returncode == status, stderr
    assert not (tmp_path / 'launch_env').exists()
    assert temp_dirs_left(tmp_path) == []


SIGNAL_FUNCTIONS = ['end', 'job_is_this_script', 'forward', 'on_signal']


def script_functions():
    # Shell code that defines the script's own signal functions, as it has them.
    script = PREFIX / 'lib' / PACKAGE / 'start_ben_sim.bash'
    return ''.join(f'eval "$(sed -n \'/^{name}() {{/,/^}}/p\' "{script}")"\n'
                   for name in SIGNAL_FUNCTIONS)


def test_start_ben_sim_forwards_int_as_term_until_the_job_execs(tmp_path):
    # While the job is still the script's bash (a subshell, the same command
    # line), INT goes as TERM; once it has exec'ed, INT goes as INT. kill only
    # records here; both jobs are then killed.
    program = (
        script_functions()
        + f'kill() {{ echo "$*" >> "{tmp_path}/kills"; }}\n'
        '( while :; do sleep 0.1; done ) &\n'
        'launch_pid=$! && subshell=$!\n'
        'forward INT && forward TERM\n'
        'sleep 30 &\n'
        'launch_pid=$! && execed=$!\n'
        'for _ in $(seq 200); do\n'
        '  read -r -d "" arg0 < "/proc/$execed/cmdline" && [ "$arg0" = sleep ] && break\n'
        '  sleep 0.05\n'
        'done\n'
        'forward INT\n'
        'builtin kill -KILL "$subshell" "$execed"; wait\n'
        'echo "$subshell $execed"\n')
    result = subprocess.run(['bash', '-c', program], capture_output=True, text=True,
                            timeout=30)
    subshell, execed = result.stdout.split()
    assert (tmp_path / 'kills').read_text().splitlines() == [
        f'-TERM {subshell}', f'-TERM {subshell}', f'-INT {execed}']


def launch_block_with_a_held_signal(tmp_path, received):
    # Runs the script's own signal functions and its own launch block (from
    # `launching=1` to the forward of a held signal) with a stub ros2, as if
    # `received` arrived after `launching=1` and before the job's pid was
    # known: on_signal holds it and writes the marker, the job reads the
    # marker and exits without running launch, and the held-signal line
    # forwards it. forward is wrapped to record what that line passes it.
    script = PREFIX / 'lib' / PACKAGE / 'start_ben_sim.bash'
    environment = stub_environment(tmp_path)
    (tmp_path / 'signal_dir').mkdir()
    program = (
        script_functions()
        + f'block="$(sed -n \'/^launching=1$/,/^\\[ -n "\\$pending" \\]/p\' "{script}")"\n'
        'case "$block" in *\'&& forward "$pending"\'*) ;; *) exit 99 ;; esac\n'
        f'signal_dir="{tmp_path}/signal_dir"\n'
        'eval "real_$(declare -f forward)"\n'
        f'forward() {{ echo "forward $* $launch_pid" >> "{tmp_path}/forwards"; real_forward "$@"; }}\n'
        'launch_pid="" launching=1 pending=""\n'
        f'on_signal {received} 130\n'
        'eval "$block"\n'
        'wait "$launch_pid"\n'
        'echo "status=$? pid=$launch_pid pending=$pending"\n')
    result = subprocess.run(['bash', '-c', program], capture_output=True, text=True,
                            env=environment, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    return dict(f.split('=', 1) for f in result.stdout.split())


# A held INT is forwarded as TERM to the job's bash, which can end it (143)
# between its trap reset and its marker check.
@pytest.mark.parametrize('received, statuses', [('INT', {'130', '143'}), ('TERM', {'143'})])
def test_start_ben_sim_ends_the_job_on_a_signal_held_during_the_start(tmp_path, received,
                                                                      statuses):
    fields = launch_block_with_a_held_signal(tmp_path, received)
    assert fields['pending'] == received
    assert (tmp_path / 'signal_dir' / 'signal').read_text().strip() == received
    # The held-signal line forwarded it to the job's pid...
    assert (tmp_path / 'forwards').read_text().splitlines() == [
        f'forward {received} {fields["pid"]}']
    # ...and the job, having read the marker, never ran launch.
    assert fields['status'] in statuses
    assert not (tmp_path / 'launch_env').exists()


def ignored_signals(path):
    # The SigIgn line of /proc/<pid>/status: a hex mask, bit n-1 for signal n.
    # The stub reads grep's own (/proc/self), not its own: bash ignores
    # QUIT in itself and restores it in what it execs, so the stub's $$ would
    # show QUIT ignored whatever it was given; grep shows what it inherited,
    # as ros2 launch would.
    mask = int(path.read_text().split()[1], 16)
    return {signum for signum in (signal.SIGINT, signal.SIGQUIT)
            if mask & (1 << (signum - 1))}


def test_start_ben_sim_launch_keeps_int_and_quit(tmp_path):
    process = start_ben_sim(stub_environment(tmp_path))
    stdout, stderr = process.communicate(timeout=30)
    assert process.returncode == 0, stdout + stderr
    assert ignored_signals(tmp_path / 'launch_sigign') == set()


# The RMW warning of ben_core_launch.py (ben_project11#35)


@pytest.mark.parametrize('rmw', [None, '', 'rmw_fastrtps_cpp', 'rmw_zenoh_cpp'])
def test_rmw_warning_for_other_rmws(rmw):
    message = load('ben_core_launch.py').rmw_warning(rmw)
    assert 'start_ben_sim.bash' in message and 'rmw_cyclonedds_cpp' in message
    assert 'ben_project11#35' in message and 'ben_project11#36' in message


def cyclone_uri(*domains, root='<CycloneDDS>'):
    # A CYCLONEDDS_URI of the given Domain elements, each (attributes, interfaces).
    body = ''.join(
        f'<Domain{attributes}><General><Interfaces>{interfaces}</Interfaces></General></Domain>'
        for attributes, interfaces in domains)
    return f'{root}{body}</CycloneDDS>'


LO = '<NetworkInterface name="lo" multicast="true"/>'


@pytest.mark.parametrize('uri, domain_id', [
    (SIM_URI, None),
    (SIM_URI, '7'),                                                 # no id: every domain
    (cyclone_uri(('', '<NetworkInterface multicast="true" name="lo"/>')), None),  # attribute order
    (cyclone_uri(('', '<NetworkInterface name="lo"/>')), None),
    (cyclone_uri((' id="any"', LO)), '3'),
    (cyclone_uri((' id="3"', LO)), '3'),
    (cyclone_uri((' id="3"', '<NetworkInterface name="eth0"/>'), (' id="any"', LO)), None),
    (cyclone_uri(('', '<!-- <NetworkInterface name="eth0"/> -->' + LO)), None),
    (cyclone_uri(('', LO), root='<CycloneDDS xmlns="https://cdds.io/config">'), None),
])
def test_no_rmw_warning_on_cyclone_on_loopback_alone(uri, domain_id):
    assert load('ben_core_launch.py').rmw_warning('rmw_cyclonedds_cpp', uri, domain_id) is None


@pytest.mark.parametrize('uri, domain_id', [
    (None, None), ('', None), ('/home/user/cyclonedds.xml', None),
    ('file:///home/user/cyclonedds.xml', None), ('<CycloneDDS', None),
    ('<CycloneDDS><Domain><Discovery><ParticipantIndex>none</ParticipantIndex>'
     '</Discovery></Domain></CycloneDDS>', None),
    (cyclone_uri(('', LO + '<NetworkInterface name="eth0"/>')), None),   # lo and the LAN
    (cyclone_uri(('', LO), ('', '<NetworkInterface name="eth0"/>')), None),
    (cyclone_uri((' id="5"', LO)), None),                    # lo only for another domain
    (cyclone_uri((' id="5"', LO)), '0'),
    (cyclone_uri(('', LO)).replace('<Domain>', '<Domain><General>'
                                   '<NetworkInterfaceAddress>eth0</NetworkInterfaceAddress>'
                                   '</General>'), None),
    (cyclone_uri(('', '<!-- ' + LO + ' -->')), None),        # lo only in a comment
    (cyclone_uri(('', '<NetworkInterface address="127.0.0.1"/>')), None),
])
def test_rmw_warning_on_cyclone_off_loopback(uri, domain_id):
    # Cyclone with any interface but lo, or none named, goes out on the LAN.
    message = load('ben_core_launch.py').rmw_warning('rmw_cyclonedds_cpp', uri, domain_id)
    assert 'CYCLONEDDS_URI' in message and 'LAN' in message
    assert 'start_ben_sim.bash' in message and 'ben_project11#36' in message


class Recorder:
    def __init__(self):
        self.warnings = []

    def warning(self, message):
        self.warnings.append(message)


@pytest.mark.parametrize('is_simulator, rmw, uri, warned', [
    ('false', None, None, False),       # the real boat: never warned, whatever its RMW
    ('false', 'rmw_fastrtps_cpp', None, False),
    ('false', 'rmw_cyclonedds_cpp', None, False),
    ('False', None, None, False),
    ('true', None, None, True),         # the sim on Fast DDS
    ('true', 'rmw_fastrtps_cpp', SIM_URI, True),
    ('True', 'rmw_fastrtps_cpp', None, True),
    ('true', 'rmw_zenoh_cpp', None, True),
    ('true', 'rmw_cyclonedds_cpp', None, True),       # Cyclone on the LAN
    ('true', 'rmw_cyclonedds_cpp', SIM_URI, False),   # the sim through start_ben_sim.bash
])
def test_rmw_warning_only_for_the_sim(monkeypatch, is_simulator, rmw, uri, warned):
    module = load('ben_core_launch.py')
    recorder = Recorder()
    monkeypatch.setattr(module, 'get_logger', lambda name: recorder)
    for name, value in (('RMW_IMPLEMENTATION', rmw), ('CYCLONEDDS_URI', uri),
                        ('ROS_DOMAIN_ID', None)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    [guard] = [e for e in module.generate_launch_description().entities
               if isinstance(e, OpaqueFunction)]
    context = LaunchContext()
    context.launch_configurations['is_simulator'] = is_simulator
    guard.visit(context)
    assert bool(recorder.warnings) == warned, recorder.warnings
