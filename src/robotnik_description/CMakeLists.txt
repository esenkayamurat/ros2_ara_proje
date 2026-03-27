cmake_minimum_required(VERSION 3.8)
project(robotnik_description)

# Derleyici uyarıları (iyi pratik)
if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# ament_cmake bul
find_package(ament_cmake REQUIRED)

# Bu paket sadece dosya (XACRO, launch, rviz) içerdiği için
# derleme adımı yok. Sadece install kuralları tanımlıyoruz.

# urdf/ klasörünü install et
install(
  DIRECTORY urdf/
  DESTINATION share/${PROJECT_NAME}/urdf
)

# meshes/ klasörünü install et
install(
  DIRECTORY meshes/
  DESTINATION share/${PROJECT_NAME}/meshes
)

# launch/ klasörünü install et
install(
  DIRECTORY launch/
  DESTINATION share/${PROJECT_NAME}/launch
)

# rviz/ klasörünü install et
install(
  DIRECTORY rviz/
  DESTINATION share/${PROJECT_NAME}/rviz
)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()