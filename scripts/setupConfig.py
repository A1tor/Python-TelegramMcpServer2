import json
import sys
import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent


class ConfigChangeHandler(FileSystemEventHandler):
    """Watch for changes to both config files and trigger sync"""
    
    def __init__(self, config_file: str, claude_config_file: str, callback):
        self.config_file = Path(config_file).resolve()
        self.claude_config_file = Path(claude_config_file).resolve()
        self.callback = callback
        self.last_modified = {}
    
    def on_modified(self, event: FileModifiedEvent):
        event_path = Path(event.src_path).resolve()
        current_time = time.time()
        file_key = str(event_path)
        
        # Debounce: ignore changes within 0.5 seconds
        if file_key not in self.last_modified or current_time - self.last_modified[file_key] > 0.5:
            self.last_modified[file_key] = current_time
            
            if event_path == self.config_file:
                print(f"📝 Detected change in mcpServersConfig.json")
                try:
                    self.callback(str(self.config_file), str(self.claude_config_file))
                except Exception as e:
                    print(f"❌ Error: {e}")
            elif event_path == self.claude_config_file:
                print(f"📝 Detected change in claude_desktop_config.json")
                try:
                    self.callback(str(self.config_file), str(self.claude_config_file))
                except Exception as e:
                    print(f"❌ Error: {e}")


def update_claude_config(config_file: str, claude_config_file: str) -> None:
    """
    Sync mcpServers between config_file and claude_desktop_config.json.
    Replaces entire mcpServers section to match source config.
    
    Args:
        config_file: Path to mcpServersConfig.json
        claude_config_file: Path to claude_desktop_config.json
    """
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        mcp_servers = config['configValue'].get('mcpServers', {})
        
        # Load existing Claude config
        if Path(claude_config_file).exists():
            with open(claude_config_file, 'r', encoding='utf-8') as f:
                claude_config = json.load(f)
        else:
            claude_config = {}
        
        # Replace entire mcpServers section (not just update)
        claude_config['mcpServers'] = mcp_servers
        
        # Write updated config
        with open(claude_config_file, 'w', encoding='utf-8') as f:
            json.dump(claude_config, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Synced mcpServers: {len(mcp_servers)} server(s)")
    except Exception as e:
        print(f"❌ Sync error: {e}")


def watch_config(config_file: str, claude_config_file: str) -> None:
    """Watch both config files for changes and auto-sync"""
    config_path = Path(config_file).resolve()
    claude_path = Path(claude_config_file).resolve()
    
    # Ensure claude config directory exists
    claude_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"🔍 Watching mcpServersConfig: {config_path}")
    print(f"🔍 Watching claudeConfig:    {claude_path}\n")
    
    # Initial sync
    update_claude_config(str(config_path), str(claude_path))
    print()
    
    # Setup watchers for both directories
    handler = ConfigChangeHandler(str(config_path), str(claude_path), update_claude_config)
    observer = Observer()
    
    config_dir = config_path.parent
    claude_dir = claude_path.parent
    
    observer.schedule(handler, str(config_dir), recursive=False)
    if config_dir != claude_dir:
        observer.schedule(handler, str(claude_dir), recursive=False)
    
    observer.start()
    
    try:
        print("⏱️  Listening for changes... (Press Ctrl+C to stop)\n")
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n✅ Stopped watching")
        observer.stop()
    observer.join()


if __name__ == '__main__':
    config_file = Path(sys.argv[1] if len(sys.argv) > 1 else 'config/mcpServersConfig.json').resolve()
    
    # Read configDirectory from config file
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    claude_config_path = Path(config['configDirectory']) / 'claude_desktop_config.json'
    
    watch_config(str(config_file), str(claude_config_path))