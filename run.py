#!/usr/bin/env python3
"""
Pike Island Application Runner
Simplified entry point for the application
"""

import os
import sys
from pathlib import Path

# Add the current directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set up environment
from dotenv import load_dotenv
load_dotenv()

from config.settings import Settings
import logging

# Configure logging
logging.basicConfig(
    level=getattr(logging, Settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Settings.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def main():
    """Main entry point"""
    logger.info("Starting Pike Island Data Integration Platform")
    logger.info(f"Configuration: {Settings.to_dict()}")
    
    try:
        # Import and run the Dash app
        from app import app
        
        logger.info(f"Starting server on {Settings.HOST}:{Settings.PORT}")
        app.run(
            debug=Settings.DEBUG,
            host=Settings.HOST,
            port=Settings.PORT
        )
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()