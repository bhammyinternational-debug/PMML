import sys
sys.path.insert(0, 'E:\\app')

try:
    from app.main import app
    print("✅ Successfully imported FastAPI app")
    print(f"App object: {type(app)}")
    print(f"Routers included: {app.routes}")
except Exception as e:
    print(f"❌ Import error: {e}")
    import traceback
    traceback.print_exc()