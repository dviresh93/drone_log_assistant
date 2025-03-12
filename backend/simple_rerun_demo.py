import rerun as rr
import numpy as np
import os
import tempfile
import uuid
from datetime import datetime

class SimpleRerunDemo:
    """A simple Rerun demo that creates a basic 3D visualization"""
    
    def create_demo_recording(self, demo_id=None):
        """Create a simple demo recording with basic 3D shapes"""
        try:
            # Generate a unique ID if not provided
            if demo_id is None:
                demo_id = str(uuid.uuid4())
            
            # Set up the recording path
            recording_path = os.path.join(tempfile.gettempdir(), f"rerun_demo_{demo_id}.rrd")
            print(f"Creating simple Rerun demo at: {recording_path}")
            
            # Initialize Rerun
            rr.init("simple_rerun_demo", recording_path=recording_path)
            print("Initialized Rerun for simple demo")
            
            # Create a simple timeline
            timeline_steps = 100
            
            # Add a 3D coordinate system
            rr.log("world", rr.ViewCoordinates.RIGHT_HAND_Z_UP, timeless=True)
            
            # Create a simple animation of a cube moving in a circle
            radius = 5.0
            for i in range(timeline_steps):
                t = i / timeline_steps * 2 * np.pi
                x = radius * np.cos(t)
                y = radius * np.sin(t)
                z = np.sin(t * 2) * 2
                
                # Log a 3D box
                rr.log(
                    "world/cube",
                    rr.Box3D(
                        half_size=[1.0, 1.0, 1.0],
                        center=[x, y, z],
                        color=[1.0, 0.0, 0.0, 0.8]
                    ),
                    time_seconds=i * 0.1
                )
                
                # Log a 3D arrow showing the direction of movement
                next_t = (i + 1) / timeline_steps * 2 * np.pi
                next_x = radius * np.cos(next_t)
                next_y = radius * np.sin(next_t)
                next_z = np.sin(next_t * 2) * 2
                
                direction = np.array([next_x - x, next_y - y, next_z - z])
                direction = direction / np.linalg.norm(direction) * 2.0
                
                rr.log(
                    "world/direction",
                    rr.Arrow3D(
                        origin=[x, y, z],
                        vector=direction,
                        color=[0.0, 1.0, 0.0, 0.8]
                    ),
                    time_seconds=i * 0.1
                )
                
                # Add some text
                rr.log(
                    "world/text",
                    rr.TextAnnotation(f"Frame {i}"),
                    time_seconds=i * 0.1
                )
            
            # Add a grid for reference
            rr.log(
                "world/grid",
                rr.Points3D(
                    positions=np.array([
                        [x, y, 0] for x in range(-10, 11, 2) for y in range(-10, 11, 2)
                    ]),
                    colors=np.array([
                        [0.5, 0.5, 0.5, 1.0] for _ in range(121)
                    ]),
                    radii=0.1
                ),
                timeless=True
            )
            
            # Add a timestamp
            rr.log(
                "info/timestamp",
                rr.TextDocument(f"Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"),
                timeless=True
            )
            
            # Flush the recording to disk
            rr.flush()
            print(f"Flushed Rerun recording to {recording_path}")
            
            # Check if the file was created
            if os.path.exists(recording_path):
                file_size = os.path.getsize(recording_path)
                print(f"Recording file created successfully. Size: {file_size} bytes")
            else:
                print(f"ERROR: Recording file was not created at {recording_path}")
            
            return {
                "status": "success",
                "recording_path": recording_path,
                "recording_id": demo_id,
                "file_size": os.path.getsize(recording_path) if os.path.exists(recording_path) else 0
            }
            
        except Exception as e:
            import traceback
            print(f"Error creating simple Rerun demo: {str(e)}")
            print(traceback.format_exc())
            return {
                "status": "error",
                "error": str(e)
            } 