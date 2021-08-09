#!/bin/bash

# build installer
dist_dir=".dist"
dist_file="${dist_dir}/quant-tradesys-utils"
mkdir -p "${dist_dir}"
rm -f "${dist_file}.*"
tar czf "${dist_file}.tar.gz" \
  setup.py requirements.txt quant_tradesys_utils

cat - "${dist_file}.tar.gz" > "${dist_file}.sh" << EOF
#!/bin/bash

set -e

ARCHIVE_PATH="\$(realpath "\${BASH_SOURCE[0]}")"
INSTALL_TEMP="/tmp/quant-tradesys-utils-installer"
rm -rf "\${INSTALL_TEMP}"
mkdir -p "\${INSTALL_TEMP}" && cd "\${INSTALL_TEMP}"
sed '0,/^#EOF#$/d' "\${ARCHIVE_PATH}" | tar zx
pip3 install . ; exit 0
#EOF#
EOF
chmod +x "${dist_file}.sh"

# deploy
cp .dist/quant-tradesys-utils.sh \
    /media/veracrypt1/quant-tradesys-prod/ansible/roles/tradesys/files/quant-tradesys-utils.sh
