FROM node:24-bookworm

ENV COREPACK_HOME=/opt/corepack
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0

RUN rm -f /usr/local/bin/yarn /usr/local/bin/yarnpkg /usr/local/bin/pnpm /usr/local/bin/pn /usr/local/bin/pnx /usr/local/bin/pnpx \
    && npm install -g npm@12.2.3 \
    && corepack enable \
    && rm -f /usr/local/bin/pnpm /usr/local/bin/pn /usr/local/bin/pnx /usr/local/bin/pnpx \
    && mkdir -p /opt/corepack \
    && corepack prepare yarn@4.19.0 --activate \
    && npm install -g pnpm@12.31.0 \
    && chmod -R a+rwX /opt/corepack

WORKDIR /work
