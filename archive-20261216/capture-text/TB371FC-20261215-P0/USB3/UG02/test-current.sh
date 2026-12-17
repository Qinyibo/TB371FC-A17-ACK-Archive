set -euo pipefail
{
 cat input.txt
 sed -n '/^struct Profile {/,/^bool failure(/{ /^bool failure(/!p; }' "$1"
 sed -n '/^string linkPath(/,/^} \/\/ namespace/{ /^} \/\/ namespace/!p; }' "$1"
 cat operations.txt
} >"$2.cpp"
g++ -pthread -O2 -Wall -Werror -Wextra -std=c++20 "$2.cpp" -o "$2"
"./$2"
