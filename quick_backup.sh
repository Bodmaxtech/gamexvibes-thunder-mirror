#!/bin/bash
cd /workspace
mkdir -p backups
BACKUP="backups/thunder_$(date +%Y%m%d_%H%M%S).tar.gz"
echo "🔄 Creating backup..."
tar -czf "$BACKUP" game_factory*.py setup_factory.sh audio images models_3d code games 2>/dev/null
SIZE=$(du -h "$BACKUP" | cut -f1)
echo "✅ Created: $BACKUP ($SIZE)"

if [ "$1" = "upload" ]; then
    echo "📤 Uploading to VPS..."
    ssh ubuntu@69.62.126.241 "mkdir -p /home/ubuntu/thunder_backups" 2>/dev/null
    scp "$BACKUP" ubuntu@69.62.126.241:/home/ubuntu/thunder_backups/ && echo "✅ Uploaded!" || echo "❌ Upload failed"
fi

# Keep only last 5 backups
cd backups && ls -t thunder_*.tar.gz 2>/dev/null | tail -n +6 | xargs -r rm -f
echo "📁 Backup: /workspace/$BACKUP"
