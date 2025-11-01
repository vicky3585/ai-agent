import asyncio
import httpx
import json

async def test_agent():
    # Create a new conversation
    async with httpx.AsyncClient(timeout=120.0) as client:
        print("Creating new conversation...")
        response = await client.post("http://localhost:5000/api/conversations")
        conversation = response.json()
        conv_id = conversation["id"]
        print(f"Conversation created: {conv_id}")
        
        # Send a message asking to create a Flask app
        print("\nSending message: 'Create a simple Flask web app with a homepage'")
        response = await client.post(
            f"http://localhost:5000/api/conversations/{conv_id}/messages",
            json={"content": "Create a simple Flask web app with a homepage"}
        )
        
        result = response.json()
        print("\n=== AGENT RESPONSE ===")
        print(json.dumps(result, indent=2))
        
        # Check if the agent actually created files
        print("\n=== CHECKING IF FILES WERE CREATED ===")
        import os
        import glob
        
        # Look for Flask project files
        potential_locations = [
            "/tmp/agent_sandbox/flask*",
            "/tmp/agent_sandbox/*flask*"
        ]
        
        found_files = []
        for pattern in potential_locations:
            found_files.extend(glob.glob(pattern, recursive=True))
        
        if found_files:
            print("✅ Files were created:")
            for f in found_files:
                print(f"  - {f}")
        else:
            print("❌ No Flask project files found in sandbox")
            print("Checking sandbox contents:")
            if os.path.exists("/tmp/agent_sandbox"):
                for root, dirs, files in os.walk("/tmp/agent_sandbox"):
                    for file in files:
                        print(f"  - {os.path.join(root, file)}")

if __name__ == "__main__":
    asyncio.run(test_agent())
