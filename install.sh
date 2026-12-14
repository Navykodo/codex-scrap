#!/bin/sh
# SCRAP 0.3, codex-cli 0.177.3-r3. Works from a checkout or as a standalone download.
set -eu
export PATH=/usr/bin:/bin
umask 077

main() {
    if ! command -v apk >/dev/null || ! apk info -q -e codex-cli=0.177.3-r3; then
        echo '此补丁仅适用于安装了 codex-cli 0.177.3-r3 的 SCRAP 0.3。' >&2
        exit 1
    fi
    if [ "$(id -u)" = 0 ]; then
        echo '请用普通用户运行本脚本。安装软件包时会自动调用 doas。' >&2
        exit 1
    fi

    revision=520204fc84b9a616daa90bfbd5d294c0ccec4b1e
    expected=6f0b15a3464dcfa30867aebe1bc5dab805e3f501476cf41bcca7310bf56c2993
    temp=$(mktemp -d /tmp/scrap-download.XXXXXXXX)
    trap 'rm -rf -- "$temp"' EXIT
    trap 'exit 1' HUP INT TERM
    case "$0" in
        */install.sh) local_file=${0%/*}/fix ;;
        install.sh) local_file=./fix ;;
        *) local_file= ;;
    esac
    if [ -n "$local_file" ] && [ -f "$local_file" ]; then
        cp "$local_file" "$temp/fix"
    else
        echo '正在从 GitHub 下载 SCRAP 的 Codex 修复包，约 17 MB。'
        curl --proto '=https' --proto-redir '=https' --fail --show-error --silent --location \
            --connect-timeout 15 --retry 2 --max-time 180 -o "$temp/fix" \
            "https://raw.githubusercontent.com/Navykodo/codex-scrap/$revision/fix"
    fi
    if [ "$(sha256 -q "$temp/fix")" != "$expected" ]; then
        echo '修复包与发布版本不一致。已停止，未安装。' >&2
        exit 1
    fi
    if [ ! -t 0 ] && ( : </dev/tty ) 2>/dev/null; then
        sh "$temp/fix" </dev/tty
    else
        sh "$temp/fix"
    fi
}
main
