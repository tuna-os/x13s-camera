#!/bin/bash
# Sends the X13s camera patches upstream. Review patches/ first.
# Run "./send.sh --dry-run" to preview. Running it without that certifies the DCO in your name.
set -e
cd "$(dirname "$0")"
# git send-email is run in a container: the host copy lacks a Perl module.
if [ -z "$IN_CONTAINER" ]; then
  tty=; [ -t 0 ] && tty=-t
  passfile="$HOME/.config/x13s-camera/smtp-pass"
  [ -s "$passfile" ] || { echo "Put the Gmail app password in $passfile (chmod 600)" >&2; exit 1; }
  exec podman run --rm -i $tty -e IN_CONTAINER=1 -v "$passfile":/run/smtp-pass:ro,Z -v "$PWD":/w:Z \
    -v "$HOME/.gitconfig":/root/.gitconfig:ro -w /w docker.io/library/alpine:edge \
    sh -c 'apk add -q bash git git-email perl-authen-sasl perl-io-socket-ssl >/dev/null && exec bash ./send.sh "$@"' sh "$@"
fi
me="James Reilly <jreilly1821@gmail.com>"
out=$(mktemp -d)
cp -r patches/. "$out"
for f in "$out"/clk/*.patch "$out"/camss/000[12]*.patch; do
  git interpret-trailers --in-place --trailer "Signed-off-by: $me" "$f"
done

common=(--cc=linux-arm-msm@vger.kernel.org --cc=linux-kernel@vger.kernel.org
  --smtp-server=smtp.gmail.com --smtp-server-port=587 --smtp-encryption=tls
  --smtp-user=jreilly1821@gmail.com --smtp-pass="$(tr -d ' \n' < /run/smtp-pass)"
  --from="$me" --envelope-sender=jreilly1821@gmail.com)

git send-email "$@" "${common[@]}" \
  --to=andersson@kernel.org \
  --cc=abelvesa@kernel.org --cc=sboyd@kernel.org --cc=bmasney+clk@redhat.com \
  --cc=jbrunet+clk@baylibre.com --cc=linux-clk@vger.kernel.org \
  --cc=bryan.odonoghue@linaro.org --cc=wenmeng.liu@oss.qualcomm.com \
  "$out"/clk/*.patch

git send-email "$@" "${common[@]}" \
  --to=andersson@kernel.org --to=bod@kernel.org \
  --cc=konradybcio@kernel.org --cc=abelvesa@kernel.org --cc=mchehab@kernel.org \
  --cc=vladimir.zapolskiy@linaro.org --cc=loic.poulain@oss.qualcomm.com \
  --cc=robh@kernel.org --cc=krzk+dt@kernel.org --cc=conor+dt@kernel.org \
  --cc=linux-media@vger.kernel.org --cc=devicetree@vger.kernel.org \
  "$out"/camss/*.patch
