# Context is the repo root, for the bridge's CycloneDDS config.
FROM ros:jazzy-ros-core

RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-rmw-cyclonedds-cpp \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/ws-core
COPY src/mission-control/bridge/cyclonedds.xml ./
COPY src/outdoor/ws-core/ws_core/ ./ws_core/

# The base image's entrypoint sources ROS.
CMD ["python3", "-u", "-m", "ws_core.ws_node"]
