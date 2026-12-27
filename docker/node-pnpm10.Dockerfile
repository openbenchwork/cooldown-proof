FROM node:24-bookworm

# Historical pnpm 10.17.0 image for reproducing pnpm/pnpm#10008.
RUN npm install -g pnpm@10.17.0

WORKDIR /work
