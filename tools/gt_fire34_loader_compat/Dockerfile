# Public Jammy only; not a Unity editor image or game environment.
FROM ubuntu:22.04
RUN apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends libvulkan1 mesa-vulkan-drivers vulkan-tools xvfb xauth g++ libvulkan-dev && rm -rf /var/lib/apt/lists/*
COPY layer.cpp VkLayer_GT_fire34_draw.json /opt/gt-layer/
COPY probe.cpp run.sh /tmp/gt-loader/
RUN g++ -std=c++17 -O2 -fPIC -fvisibility=hidden -shared -Wl,-Bsymbolic -pthread /opt/gt-layer/layer.cpp -o /opt/gt-layer/libgt_fire34_draw.so && g++ -std=c++17 -O2 /tmp/gt-loader/probe.cpp -lvulkan -o /opt/gt-loader-probe && cp /tmp/gt-loader/run.sh /opt/gt-loader-run && chmod 0755 /opt/gt-loader-run && bash -n /opt/gt-loader-run && rm -rf /tmp/gt-loader /opt/gt-layer/layer.cpp
RUN dpkg-query -W libvulkan1 mesa-vulkan-drivers vulkan-tools libvulkan-dev
ENTRYPOINT ["/bin/bash","/opt/gt-loader-run"]
