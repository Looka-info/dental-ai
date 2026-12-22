# Windows setup
Install Python 3.13 and Node 24 on PATH. Extract into a writable directory. Run setup.bat online, then start.bat. The first Next compilation may take several seconds. The two server consoles must remain open. Stop both with Ctrl+C before restarting. The backend binds to 127.0.0.1:8765 and Next to 127.0.0.1:3000. Free both ports first.

If pip cannot find a wheel, check python --version and the configured package index. For npm cache errors the installer uses a user-local cache. No Docker, API key or GPU is required. Set DG_PASSWORD in the launching shell to disable automatic demo login. Environment variables are read from the process, not a dotenv loader. Set DG_DATA to a fresh directory for a clean demo. Back up the whole data directory together while stopped.
