"""
PSB initialization and setup wizard.
"""

import os
from pathlib import Path
from psb.config import Config
from psb.db import init_db


def setup_wizard() -> Config:
    """Interactive setup wizard for first-time users."""
    print("\n" + "=" * 60)
    print("Welcome to Personal Second Brain (PSB)")
    print("=" * 60 + "\n")
    
    # Database path
    default_db = str(Path.home() / '.psb' / 'psb.db')
    db_input = input(f"Database location [{default_db}]: ").strip()
    db_path = db_input or default_db
    
    # Timezone
    default_tz = "UTC"
    tz_input = input(f"Timezone [{default_tz}]: ").strip()
    timezone = tz_input or default_tz
    
    # Full name
    full_name = input("Your name (for personalization): ").strip()
    
    # Mood scale
    mood_input = input("Mood scale (1-10 or 1-5) [1-10]: ").strip()
    if mood_input == "1-5":
        mood_min, mood_max = 1, 5
    else:
        mood_min, mood_max = 1, 10
    
    # Create config
    cfg = Config()
    cfg.db_path = db_path
    cfg.timezone = timezone
    cfg.full_name = full_name
    cfg.mood_scale_min = mood_min
    cfg.mood_scale_max = mood_max
    
    # Save config
    cfg_path = Path.home() / '.psb' / 'config.json'
    cfg.save(cfg_path)
    
    # Initialize database
    print("\nInitializing database...")
    init_db(db_path)
    
    print("\n" + "=" * 60)
    print("✓ Setup complete!")
    print(f"  Database: {db_path}")
    print(f"  Config: {cfg_path}")
    print("=" * 60 + "\n")
    print("Next steps:")
    print("  psb log health    # Start logging health data")
    print("  psb briefing      # See your first briefing")
    print("  psb query tasks   # Query your tasks\n")
    
    return cfg
