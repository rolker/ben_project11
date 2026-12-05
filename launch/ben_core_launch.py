import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.actions import GroupAction
from launch.actions import IncludeLaunchDescription
from launch.actions import OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.logging import get_logger
from launch.substitutions import LaunchConfiguration
from launch.substitutions import PathJoinSubstitution
from launch.substitutions import TextSubstitution
from launch_ros.actions import Node
from launch_ros.actions import PushROSNamespace
from launch_ros.actions import SetParameter
from launch_ros.actions import SetParametersFromFile
from launch_ros.substitutions import FindPackageShare

CYCLONE = 'rmw_cyclonedds_cpp'
# What start_ben_sim.bash's CYCLONEDDS_URI holds to keep Cyclone on loopback.
LOOPBACK = '<NetworkInterface name="lo" multicast="true"/>'


def rmw_warning(rmw_implementation, cyclonedds_uri=None):
  """Return the warning for a sim not started as start_ben_sim.bash starts it, or None.

  None only on rmw_cyclonedds_cpp with a CYCLONEDDS_URI that keeps Cyclone on
  loopback. A URI given as a file is not read: it is warned about as well.
  """
  if rmw_implementation != CYCLONE:
    return (
      f'RMW_IMPLEMENTATION is {rmw_implementation or "unset (Fast DDS)"}: the ben sim is '
      f'meant to run on {CYCLONE}: start it with `ros2 run ben_project11 start_ben_sim.bash`; '
      'on Fast DDS Nav2 bringup stalls (ben_project11#35), and on rmw_zenoh_cpp the chart '
      'grids can be lost (ben_project11#36)')
  if LOOPBACK not in (cyclonedds_uri or ''):
    return (
      f'CYCLONEDDS_URI is {cyclonedds_uri or "unset"}, not the ben sim\'s loopback '
      'configuration: the sim\'s traffic, chart grids included, may go out on the LAN '
      '(ben_project11#36); start it with `ros2 run ben_project11 start_ben_sim.bash`')
  return None


def warn_if_not_cyclone(context):
  """Log rmw_warning() for this process's RMW and URI. Run only when is_simulator is true."""
  message = rmw_warning(os.environ.get('RMW_IMPLEMENTATION'), os.environ.get('CYCLONEDDS_URI'))
  if message:
    get_logger('ben_core_launch').warning(message)
  return []


def generate_launch_description():
  namespace = LaunchConfiguration('namespace')
  enable_bridge = LaunchConfiguration('enable_bridge')

  tf_prefix = LaunchConfiguration('tf_prefix')
  base_frame = LaunchConfiguration('base_frame')
  map_frame = LaunchConfiguration('map_frame')
  odom_frame = LaunchConfiguration('odom_frame')

  is_simulator = LaunchConfiguration('is_simulator')
  launch_robot_state_publisher = LaunchConfiguration('launch_robot_state_publisher')
  params_file = LaunchConfiguration('params_file')

  namespace_arg = DeclareLaunchArgument(
    "namespace", default_value=TextSubstitution(text="ben")
  )
  enable_bridge_arg = DeclareLaunchArgument(
    "enable_bridge", default_value=TextSubstitution(text="true")
  )

  tf_prefix_arg = DeclareLaunchArgument(
    "tf_prefix", default_value=namespace
  )
  base_frame_arg = DeclareLaunchArgument(
    "base_frame", default_value=PathJoinSubstitution([tf_prefix, 'base_link'])
  )
  map_frame_arg = DeclareLaunchArgument(
    "map_frame", default_value=PathJoinSubstitution([tf_prefix, 'map'])
  )
  odom_frame_arg = DeclareLaunchArgument(
    "odom_frame", default_value=PathJoinSubstitution([tf_prefix, 'odom'])
  )

  is_simulator_arg = DeclareLaunchArgument(
    "is_simulator", default_value=TextSubstitution(text="false")
  )

  launch_robot_state_publisher_arg = DeclareLaunchArgument(
    "launch_robot_state_publisher",
    default_value=TextSubstitution(text="true"),
    description='Launch robot_state_publisher. Set to false when Gazebo provides one.',
  )

  params_file_arg = DeclareLaunchArgument(
    "params_file",
    default_value=PathJoinSubstitution([
      FindPackageShare('ben_project11'),
      'config',
      'nav2_params.yaml',
    ]),
    description='Full path to the ROS2 parameters file for nav2 nodes',
  )



  return LaunchDescription([
    namespace_arg,
    enable_bridge_arg,
    tf_prefix_arg,
    base_frame_arg,
    map_frame_arg,
    odom_frame_arg,
    is_simulator_arg,
    launch_robot_state_publisher_arg,
    params_file_arg,
    # The sim runs on rmw_cyclonedds_cpp (start_ben_sim.bash); the real boat
    # (is_simulator false) sets its RMW in its own start script.
    OpaqueFunction(function=warn_if_not_cyclone, condition=IfCondition(is_simulator)),
    IncludeLaunchDescription(
      PythonLaunchDescriptionSource(
        PathJoinSubstitution([
          FindPackageShare('ben_description'),
          'launch',
          'publish_state_launch.py'
        ])
      ),
      condition=IfCondition(launch_robot_state_publisher)
    ),
    GroupAction(
      actions=[
        PushROSNamespace(namespace),
        # <remap from="local_costmap" to="sensors/lidar/lidar_costmap/costmap/costmap"/>
        SetParametersFromFile(
          filename=PathJoinSubstitution([
            FindPackageShare('ben_project11'),
            'config',
            'ben.yaml'
          ])
        ),
        SetParametersFromFile(
          filename=PathJoinSubstitution([
            FindPackageShare('ben_project11'),
            'config',
            'ben_sim.yaml'
          ]),
          condition=IfCondition(is_simulator)
        ),
        IncludeLaunchDescription(
          PythonLaunchDescriptionSource(
            PathJoinSubstitution([
              FindPackageShare('marine_autonomy'),
              'launch',
              'robot_core_launch.py'
            ])
          ),
          launch_arguments={
            'namespace': namespace,
            'enable_bridge': enable_bridge
          }.items()
        ),
        # mru_transform Provides tf2 transforms from multiple gps and motion sensor sources.
        Node(
          package='mru_transform',
          executable='mru_transform_node',
          name='mru_transform',
          emulate_tty=True,
          parameters=[
            {'base_frame': base_frame},
            {'map_frame': map_frame},
            {'odom_frame': odom_frame}
          ],
        ),
        # Sea surface estimator: publishes map → map_tide TF
        SetParameter(
          name='sea_surface_frame',
          value=PathJoinSubstitution([tf_prefix, 'map_tide'])
        ),
        IncludeLaunchDescription(
          PythonLaunchDescriptionSource(
            PathJoinSubstitution([
              FindPackageShare('mru_transform'),
              'launch',
              'sea_surface_estimator_launch.py'
            ])
          ),
        ),
        # Chart datum: publishes map → chart_datum TF (MLLW offset)
        IncludeLaunchDescription(
          PythonLaunchDescriptionSource(
            PathJoinSubstitution([
              FindPackageShare('mru_transform'),
              'launch',
              'chart_datum_launch.py'
            ])
          ),
        ),
        GroupAction(
          actions=[
            PushROSNamespace('s57'),
            IncludeLaunchDescription(
              PythonLaunchDescriptionSource(
                PathJoinSubstitution([
                  FindPackageShare('s57_grids'),
                  'launch',
                  's57_grids_launch.py'
                ])
              ),
            )
          ]
        )
      ]
    ),
    IncludeLaunchDescription(
      PythonLaunchDescriptionSource(
        PathJoinSubstitution([
          FindPackageShare('ben_project11'),
          'launch',
          'nav2_bringup_launch.py'
        ])
      ),
      launch_arguments={
        'namespace': namespace,
        'use_namespace': 'true',
        'use_composition': 'False',
        'use_respawn': 'True',
        'params_file': params_file,
      }.items()
    )
  ])
