"""OutFera backend: everything that is not drawing windows.

The UI (main.py, sidebar.py, the *.html pages) talks to the backend only through
backend.services.Services. The backend talks back to the UI only through the small
UiHooks interface in backend.web. Keep it that way and the UI can be redesigned freely.
"""