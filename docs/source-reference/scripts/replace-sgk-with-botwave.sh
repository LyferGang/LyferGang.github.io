#!/bin/bash
set -e
cd /home/gringo/lyfers-site

echo "=== Finding Bot-Wave references across all site files ==="
grep -rl "Bot-Wave" . --include="*.html" --include="*.md" --include="*.json" --include="*.xml" 2>/dev/null | while read f; do
    count=$(grep -c "Bot-Wave" "$f")
    echo "  $f ($count occurrences)"
    sed -i 's/Bot-Wave/Bot-Wave/g' "$f"
done

echo ""
echo "=== Also checking for SGK1904 (without x) ==="
grep -rl "SGK1904" . --include="*.html" --include="*.md" --include="*.json" --include="*.xml" 2>/dev/null | while read f; do
    count=$(grep -c "SGK1904" "$f")
    echo "  $f ($count occurrences)"
    sed -i 's/SGK1904/Bot-Wave/g' "$f"
done

echo ""
echo "=== Verify no Bot-Wave remains ==="
grep -r "Bot-Wave\|SGK1904" . --include="*.html" --include="*.md" --include="*.json" --include="*.xml" 2>/dev/null | head -5 || echo "All clean!"

echo ""
echo "=== Committing ==="
git add -A
git diff --cached --stat
git commit -m "$(cat <<'EOF'
Replace all Bot-Wave references with Bot-Wave

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
EOF
)" && git push origin main 2>&1 | tail -3

echo "=== Done ==="
