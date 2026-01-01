#!/bin/bash
while true; do
  if ! pgrep -f "game_factory_production.py" > /dev/null 2>&1 || ! curl -s http://localhost:8000/health | grep -q "LIVE" 2>/dev/null; then
    echo "$(date): 🚨 Factory DOWN → Auto-restart..."
    pkill -f game_factory_production.py 2>/dev/null
    nohup python3 game_factory_production.py > factory_production.log 2>&1 &
    sleep 15
    echo "$(date): ✅ Factory restarted → Health: $(curl -s http://localhost:8000/health || echo 'CHECK FAILED')"
  fi
  sleep 30
done
