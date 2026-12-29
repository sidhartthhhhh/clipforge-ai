#!/bin/sh
# Build a minimal FFmpeg from Debian's signed, security-patched source package.
# Only the formats ClipForge accepts are compiled in; there is no network protocol support.
set -eu
sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources
apt-get update
apt-get install -y --no-install-recommends build-essential dpkg-dev nasm pkg-config \
    libx264-dev libdav1d-dev
mkdir -p /build && cd /build
apt-get source ffmpeg
cd ffmpeg-*/
VIDEO=h264,hevc,vp8,vp9,mpeg4,libdav1d,mjpeg,wrapped_avframe
AUDIO=aac,mp3,mp3float,opus,vorbis,flac,ac3,eac3,pcm_s16le,pcm_s24le,pcm_f32le
./configure --prefix=/opt/ffmpeg --disable-everything --disable-autodetect --disable-network \
    --disable-doc --disable-debug --disable-ffplay --enable-gpl --enable-libx264 --enable-libdav1d \
    --enable-protocol=file,pipe \
    --enable-demuxer=mov,matroska --enable-muxer=mp4,image2 \
    --enable-decoder="$VIDEO,$AUDIO" --enable-encoder=libx264,aac,mjpeg \
    --enable-parser=h264,hevc,vp8,vp9,av1,mpeg4video,aac,mpegaudio,opus,vorbis,flac,ac3 \
    --enable-bsf=aac_adtstoasc,h264_mp4toannexb,hevc_mp4toannexb,extract_extradata,vp9_superframe_split,av1_frame_merge \
    --enable-indev=lavfi \
    --enable-filter=scale,pad,crop,setsar,fps,format,aformat,aresample,null,anull,trim,atrim,transpose,hflip,vflip,rotate,testsrc2,sine
make -j4
make install
dpkg-parsechangelog -S Version > /opt/ffmpeg/DEBIAN_SOURCE_VERSION
