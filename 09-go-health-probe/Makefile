.PHONY: build test vet static clean

build:
	go build -o healthprobe ./cmd/healthprobe

vet:
	go vet ./...

test:
	go test -race -v ./...

static:
	mkdir -p bin
	CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o bin/healthprobe-linux-amd64 ./cmd/healthprobe
	CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -trimpath -ldflags="-s -w" -o bin/healthprobe-linux-arm64 ./cmd/healthprobe

clean:
	rm -rf healthprobe bin
