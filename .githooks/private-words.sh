# Without UTF-8, accented capitals would not match their small letters.
export LC_ALL=C.UTF-8

private_words=$(
  [ -f .private-words ] && tr -d '\r' < .private-words |
    sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e '/^#/d' -e '/^$/d'
)
if [ -z "$private_words" ]; then
  echo "Commit rejected: .private-words is missing or empty. See \"Protect the commits\" in README.md" >&2
  exit 1
fi
