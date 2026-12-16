"""Start the local classroom without importing remote rendering tools."""
import os
os.environ.update(CLASSROOM_OFFLINE="1", VOXCPM2_API_URL="", VOXCPM2_STREAM_URL="", AVATAR_RENDER_COMMAND="")
from backend.app import app

if __name__ == "__main__":
    app.run(host="127.0.0.1",port=8788,threaded=True,debug=False)
