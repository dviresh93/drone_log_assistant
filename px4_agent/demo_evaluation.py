#!/usr/bin/env python3
"""
PX4 Evaluation System Demo
Demonstrates the advanced re-ranking and response evaluation capabilities.
"""

import logging
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

# Import our systems
from px4_evaluator import PX4ContextReranker, PX4ResponseEvaluator, PX4EvaluationPipeline

def demo_reranker():
    """Demonstrate context re-ranking."""
    console = Console()
    
    console.print(Panel.fit(
        "🔄 Context Re-ranking Demo", 
        style="bold blue"
    ))
    
    # Sample query
    query = "How do I configure attitude control in PX4?"
    
    # Sample retrieved chunks (simulating vector DB results)
    sample_chunks = [
        {
            'content': 'This is documentation about PX4 installation and setup procedures.',
            'metadata': {
                'file_path': 'docs/installation.md',
                'start_line': 1,
                'end_line': 50,
                'functions': '',
                'px4_module': 'unknown',
                'complexity': 2,
                'chunk_type': 'documentation'
            },
            'similarity': 0.3
        },
        {
            'content': 'class AttitudeControl { void control_attitude(float roll, float pitch, float yaw); };',
            'metadata': {
                'file_path': 'src/modules/mc_att_control/AttitudeControl.cpp',
                'start_line': 100,
                'end_line': 150,
                'functions': 'control_attitude, update_rates',
                'px4_module': 'mc_att_control: Multicopter attitude control',
                'complexity': 8,
                'chunk_type': 'class'
            },
            'similarity': 0.7
        },
        {
            'content': 'Testing framework for unit tests in PX4 development environment.',
            'metadata': {
                'file_path': 'test/unit_tests.cpp',
                'start_line': 200,
                'end_line': 250,
                'functions': 'test_setup, test_cleanup',
                'px4_module': 'test: Testing framework',
                'complexity': 3,
                'chunk_type': 'function'
            },
            'similarity': 0.4
        }
    ]
    
    console.print(f"\n🔍 Original Query: [bold cyan]{query}[/bold cyan]")
    console.print(f"📄 Retrieved {len(sample_chunks)} chunks from vector database\n")
    
    # Show original ranking
    original_table = Table(title="Original Vector DB Ranking", show_header=True)
    original_table.add_column("Rank", justify="center", style="cyan")
    original_table.add_column("File", style="yellow")
    original_table.add_column("Similarity", justify="right", style="green")
    original_table.add_column("Content Preview", width=40)
    
    for i, chunk in enumerate(sample_chunks, 1):
        metadata = chunk['metadata']
        preview = chunk['content'][:60] + "..." if len(chunk['content']) > 60 else chunk['content']
        original_table.add_row(
            str(i),
            metadata['file_path'].split('/')[-1],
            f"{chunk['similarity']:.3f}",
            preview
        )
    
    console.print(original_table)
    
    # Apply re-ranking
    reranker = PX4ContextReranker()
    reranked_chunks = reranker.rerank_contexts(query, sample_chunks, "development", max_chunks=3)
    
    console.print(f"\n🎯 After Re-ranking (Top {len(reranked_chunks)} chunks):\n")
    
    # Show re-ranked results
    reranked_table = Table(title="Re-ranked Results", show_header=True)
    reranked_table.add_column("Rank", justify="center", style="cyan")
    reranked_table.add_column("File", style="yellow") 
    reranked_table.add_column("Final Score", justify="right", style="green")
    reranked_table.add_column("Explanation", width=50)
    
    for i, chunk in enumerate(reranked_chunks, 1):
        metadata = chunk['metadata']
        score = chunk['ranking_score']
        reranked_table.add_row(
            str(i),
            metadata['file_path'].split('/')[-1],
            f"{score.final_score:.3f}",
            score.explanation
        )
    
    console.print(reranked_table)
    
    console.print("\n💡 Notice how the attitude control code moved to the top despite lower vector similarity!")

def demo_response_evaluation():
    """Demonstrate response evaluation."""
    console = Console()
    
    console.print(Panel.fit(
        "📊 Response Evaluation Demo", 
        style="bold green"
    ))
    
    query = "How do I calibrate the compass on Pixhawk?"
    
    # Sample responses with different quality levels
    responses = [
        {
            "name": "Poor Response",
            "text": "Use QGC."
        },
        {
            "name": "Average Response", 
            "text": "Connect to QGroundControl and go to the sensor calibration section. Follow the steps for compass calibration."
        },
        {
            "name": "Good Response",
            "text": "To calibrate the compass on Pixhawk:\n1. Connect to QGroundControl\n2. Go to Vehicle Setup > Sensors\n3. Click 'Compass' and follow the calibration wizard\n4. Rotate the vehicle in all orientations as instructed\n5. Verify calibration was successful\n\nNote: Ensure you're away from magnetic interference during calibration."
        }
    ]
    
    # Sample context chunks
    context_chunks = [
        {
            'content': 'compass_calibration_start() function initializes calibration sequence',
            'metadata': {
                'file_path': 'src/modules/sensors/compass_calibration.cpp',
                'functions': 'compass_calibration_start, calibration_update',
                'px4_module': 'sensors: Sensor calibration'
            }
        }
    ]
    
    evaluator = PX4ResponseEvaluator()
    
    results_table = Table(title="Response Quality Evaluation", show_header=True)
    results_table.add_column("Response Type", style="cyan")
    results_table.add_column("Overall Score", justify="right", style="white")
    results_table.add_column("Completeness", justify="right", style="blue")
    results_table.add_column("PX4 Specific", justify="right", style="green")
    results_table.add_column("Actionability", justify="right", style="yellow")
    results_table.add_column("Safety", justify="right", style="red")
    
    for response in responses:
        evaluation = evaluator.evaluate_response(
            query, response["text"], context_chunks, "configuration"
        )
        
        results_table.add_row(
            response["name"],
            f"{evaluation.overall_score:.3f}",
            f"{evaluation.completeness_score:.3f}",
            f"{evaluation.px4_specific_score:.3f}",
            f"{evaluation.actionability_score:.3f}",
            f"{evaluation.safety_consideration_score:.3f}"
        )
    
    console.print(results_table)
    
    # Show detailed feedback for the good response
    best_response = responses[2]["text"]
    best_evaluation = evaluator.evaluate_response(query, best_response, context_chunks, "configuration")
    
    console.print(f"\n✅ Best Response Feedback:")
    console.print(f"   {best_evaluation.feedback}")
    
    if best_evaluation.suggested_improvements:
        console.print(f"\n🔧 Suggested Improvements:")
        for improvement in best_evaluation.suggested_improvements:
            console.print(f"   • {improvement}")

def demo_complete_pipeline():
    """Demonstrate the complete evaluation pipeline."""
    console = Console()
    
    console.print(Panel.fit(
        "🚀 Complete Evaluation Pipeline Demo", 
        style="bold magenta"
    ))
    
    # Sample scenario
    query = "What sensors are required for autonomous flight?"
    
    # Sample retrieved chunks
    retrieved_chunks = [
        {
            'content': 'IMU provides acceleration and angular velocity measurements for attitude estimation',
            'metadata': {
                'file_path': 'src/drivers/imu/imu_driver.cpp',
                'functions': 'read_accel, read_gyro',
                'px4_module': 'sensors: IMU driver',
                'complexity': 6,
                'chunk_type': 'function'
            },
            'similarity': 0.6
        },
        {
            'content': 'GPS driver implementation for position estimation and navigation',
            'metadata': {
                'file_path': 'src/drivers/gps/gps_driver.cpp', 
                'functions': 'read_position, get_satellite_count',
                'px4_module': 'sensors: GPS driver',
                'complexity': 7,
                'chunk_type': 'function'
            },
            'similarity': 0.5
        }
    ]
    
    # Sample generated response
    generated_response = """For autonomous flight, PX4 requires these essential sensors:

**Mandatory Sensors:**
• IMU (accelerometer + gyroscope) - for attitude estimation
• Magnetometer - for heading reference  
• Barometer - for altitude estimation

**Recommended for Autonomy:**
• GPS - for position estimation and navigation
• Airspeed sensor (for fixed-wing) - for airspeed control

The EKF2 estimator fuses these sensor inputs to provide accurate state estimation."""
    
    # Run complete pipeline
    pipeline = PX4EvaluationPipeline()
    
    console.print(f"🔍 Processing query: [cyan]{query}[/cyan]\n")
    
    result = pipeline.process_query(
        query, retrieved_chunks, generated_response, "hardware", improve_if_needed=False
    )
    
    # Display results
    evaluation = result['evaluation']
    
    console.print("📊 Evaluation Results:")
    console.print(f"   Overall Score: {evaluation.overall_score:.3f}")
    console.print(f"   Recommendation: {result['recommendation']}")
    console.print(f"   Processing Time: {result['processing_time_seconds']:.3f}s")
    
    # Show re-ranking improvements
    reranked_chunks = result['reranked_chunks']
    console.print(f"\n🎯 Re-ranking Results:")
    for i, chunk in enumerate(reranked_chunks, 1):
        metadata = chunk['metadata']
        score = chunk.get('ranking_score')
        if score:
            console.print(f"   {i}. {metadata['file_path']} (Score: {score.final_score:.3f})")

def main():
    """Run all demos."""
    # Suppress logging for cleaner demo output
    logging.basicConfig(level=logging.ERROR)
    
    console = Console()
    
    console.print(Panel.fit(
        "🎯 PX4 Evaluation System Demonstration\n\n"
        "This demo showcases how the evaluation system improves\n"
        "response quality through re-ranking and evaluation.",
        title="Welcome",
        border_style="bold blue"
    ))
    
    try:
        # Demo 1: Context Re-ranking
        demo_reranker()
        
        console.print("\n" + "="*80 + "\n")
        
        # Demo 2: Response Evaluation  
        demo_response_evaluation()
        
        console.print("\n" + "="*80 + "\n")
        
        # Demo 3: Complete Pipeline
        demo_complete_pipeline()
        
        console.print(Panel.fit(
            "✨ Demo Complete!\n\n"
            "The evaluation system provides:\n"
            "• Smart context re-ranking for better relevance\n"
            "• Comprehensive response quality scoring\n" 
            "• Automatic improvement suggestions\n"
            "• PX4-specific domain knowledge\n\n"
            "Ready to enhance your PX4 assistant! 🚁",
            title="Summary",
            border_style="bold green"
        ))
        
    except Exception as e:
        console.print(f"❌ Demo error: {e}", style="red")
        console.print("Make sure you have all required dependencies installed.")

if __name__ == "__main__":
    main() 