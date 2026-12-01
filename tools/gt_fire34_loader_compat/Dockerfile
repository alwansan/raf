# Same public Jammy base digest as Actual46672625971, not a Unity image.
FROM ubuntu@sha256:b000e69a50ff940390233025e7a337fb8469b509e2334fa4d018ac30f3e18cdb
SHELL ["/bin/bash","-o","pipefail","-c"]
# Jammy's minimal image may not yet have a CA bundle. Bootstrap TLS only
# from the hosted runner's packaged public Mozilla roots, never custom roots.
COPY runner-mozilla-ca.pem /tmp/gt-public-ca.pem
RUN set -euo pipefail; \
    keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg; \
    test -s "$keyring"; \
    test -s /tmp/gt-public-ca.pem; \
    list=/tmp/gt-jammy-signed.list; \
    for suite in jammy jammy-updates jammy-backports; do \
        printf 'deb [signed-by=%s] https://archive.ubuntu.com/ubuntu %s main restricted universe multiverse\n' "$keyring" "$suite"; \
    done > "$list"; \
    printf 'deb [signed-by=%s] https://security.ubuntu.com/ubuntu jammy-security main restricted universe multiverse\n' "$keyring" >> "$list"; \
    opts=(-o "Dir::Etc::sourcelist=$list" -o Dir::Etc::sourceparts=- \
        -o Acquire::Retries=0 -o Acquire::https::Timeout=20 \
        -o APT::Update::Error-Mode=any -o Acquire::Check-Valid-Until=true \
        -o Acquire::AllowInsecureRepositories=false -o Acquire::AllowDowngradeToInsecureRepositories=false \
        -o APT::Get::AllowUnauthenticated=false \
        -o Acquire::https::CaInfo=/tmp/gt-public-ca.pem \
        -o Acquire::https::Verify-Peer=true -o Acquire::https::Verify-Host=true \
        -o Acquire::https::AllowRedirect=false); \
    rm -rf /var/lib/apt/lists/*; \
    echo 'GT_FIRE34_PUBLIC_APT_PHASE=signed_https_update'; \
    apt-get "${opts[@]}" update; \
    for suite in jammy jammy-updates jammy-backports; do \
        test -s "/var/lib/apt/lists/archive.ubuntu.com_ubuntu_dists_${suite}_InRelease"; \
    done; \
    test -s /var/lib/apt/lists/security.ubuntu.com_ubuntu_dists_jammy-security_InRelease; \
    echo 'GT_FIRE34_PUBLIC_APT_INDEX=PASS signed_inrelease=4'; \
    echo 'GT_FIRE34_PUBLIC_APT_PHASE=install'; \
    DEBIAN_FRONTEND=noninteractive apt-get "${opts[@]}" install -y -qq --no-install-recommends libvulkan1 mesa-vulkan-drivers vulkan-tools xvfb xauth g++ libvulkan-dev; \
    dpkg-query -W libvulkan1 mesa-vulkan-drivers vulkan-tools xvfb xauth g++ libvulkan-dev; \
    echo 'GT_FIRE34_PUBLIC_APT_PACKAGES=PASS'; \
    rm -rf /var/lib/apt/lists/*; \
    rm -f "$list" /tmp/gt-public-ca.pem
COPY layer.cpp VkLayer_GT_fire34_draw.json /opt/gt-layer/
COPY probe.cpp run.sh /tmp/gt-loader/
RUN g++ -std=c++17 -O2 -fPIC -fvisibility=hidden -shared -Wl,-Bsymbolic -pthread /opt/gt-layer/layer.cpp -o /opt/gt-layer/libgt_fire34_draw.so && g++ -std=c++17 -O2 /tmp/gt-loader/probe.cpp -lvulkan -o /opt/gt-loader-probe && cp /tmp/gt-loader/run.sh /opt/gt-loader-run && chmod 0755 /opt/gt-loader-run && bash -n /opt/gt-loader-run && rm -rf /tmp/gt-loader /opt/gt-layer/layer.cpp
RUN dpkg-query -W libvulkan1 mesa-vulkan-drivers vulkan-tools libvulkan-dev
ENTRYPOINT ["/bin/bash","/opt/gt-loader-run"]
