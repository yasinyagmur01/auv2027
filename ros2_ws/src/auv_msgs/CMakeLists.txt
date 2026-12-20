cmake_minimum_required(VERSION 3.8)
project(auv_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)
find_package(builtin_interfaces REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/Scalar.msg"
  "msg/Attitude.msg"
  "msg/FcState.msg"
  "msg/Gnss.msg"
  "msg/Battery.msg"
  "msg/EkfStatus.msg"
  "msg/StatusText.msg"
  "msg/ManualCommand.msg"
  "msg/ArmRequest.msg"
  "msg/ModeRequest.msg"
  "msg/VerticalState.msg"
  "msg/Pose2D.msg"
  "msg/TrackPoint.msg"
  "msg/Track.msg"
  "msg/MissionState.msg"
  "msg/MissionEvent.msg"
  "msg/Capabilities.msg"
  DEPENDENCIES std_msgs builtin_interfaces
)

ament_package()
