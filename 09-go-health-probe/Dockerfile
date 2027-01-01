# 09-go-health-probe: Multi-stage build für statische Binary
# Usage: docker build -t fisi-healthprobe .

# Build stage
FROM golang:1.22-alpine AS builder

WORKDIR /src

# Dependencies cachen
COPY go.mod go.sum* ./
RUN go mod download

# Source kopieren & builden (CGO_ENABLED=0 für static binary)
COPY . .
RUN CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build \
    -trimpath \
    -ldflags="-s -w" \
    -o /healthprobe \
    ./cmd/healthprobe

# Runtime stage: minimal (scratch oder alpine für ca-certificates)
FROM alpine:3.20

# ca-certificates für HTTPS/TLS-Prüfungen
RUN apk add --no-cache ca-certificates

WORKDIR /app
COPY --from=builder /healthprobe /healthprobe
COPY targets.example.json /app/targets.example.json

# Non-root user
RUN adduser -D -H -u 1000 probeuser
USER probeuser

ENTRYPOINT ["/healthprobe"]
CMD ["-targets", "/app/targets.example.json", "-json"]
