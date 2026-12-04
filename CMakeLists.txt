cmake_minimum_required(VERSION 3.14.4)
project(ben_project11)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch DESTINATION share/${PROJECT_NAME})
install(DIRECTORY config DESTINATION share/${PROJECT_NAME})
# The ben sim's start script (rmw_zenoh_cpp and its router, ben_project11#35)
# and the file other shells source to join it.
install(PROGRAMS scripts/start_ben_sim.bash scripts/ben_sim_env.bash
  DESTINATION lib/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  # The tests read the installed files, so they run after colcon build.
  # They find them through the install prefix passed here, and put it first
  # on AMENT_PREFIX_PATH themselves while they run.
  ament_add_pytest_test(test_launch_and_config test/test_launch_and_config.py
    ENV BEN_PROJECT11_INSTALL_PREFIX=${CMAKE_INSTALL_PREFIX}
    TIMEOUT 120
  )
  # Starts the stock bt_navigator with BEN's bt_task_navigator parameters
  # and configures it; isolated so that it does not meet other tests' nodes.
  find_package(ament_cmake_ros REQUIRED)
  ament_add_ros_isolated_pytest_test(test_bt_navigator_params test/test_bt_navigator_params.py
    ENV BEN_PROJECT11_INSTALL_PREFIX=${CMAKE_INSTALL_PREFIX}
    TIMEOUT 120
  )
endif()

ament_package()
