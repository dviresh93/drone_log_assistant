#!/usr/bin/env python3
"""
Knowledge Validation Tool
Validates that the system can actually answer domain questions before claiming completion.
"""

import asyncio
import sys
import os
from typing import Dict, List, Tuple
from dataclasses import dataclass

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

@dataclass
class KnowledgeTest:
    question: str
    expected_keywords: List[str]
    min_confidence: float = 0.7
    category: str = "general"

@dataclass
class KnowledgeReport:
    total_tests: int
    passed_tests: int
    failed_tests: int
    knowledge_completeness: float
    missing_knowledge: List[str]
    recommendations: List[str]

class KnowledgeValidator:
    def __init__(self):
        self.px4_tests = [
            KnowledgeTest(
                question="What does nav_state 2 mean in PX4?",
                expected_keywords=["POSCTL", "position control"],
                min_confidence=0.8,
                category="navigation"
            ),
            KnowledgeTest(
                question="What is MPC_XY_VEL_MAX parameter?",
                expected_keywords=["maximum", "velocity", "horizontal"],
                min_confidence=0.8,
                category="parameters"
            ),
            KnowledgeTest(
                question="What is the vehicle_status message?",
                expected_keywords=["vehicle", "status", "message"],
                min_confidence=0.7,
                category="messages"
            ),
            KnowledgeTest(
                question="What does SYSTEM_ERROR_MOTOR_FAILURE mean?",
                expected_keywords=["motor", "failure", "error"],
                min_confidence=0.7,
                category="error_codes"
            )
        ]
        
        self.flight_tests = [
            KnowledgeTest(
                question="What happened at timestamp 5:30?",
                expected_keywords=["timestamp", "flight"],
                min_confidence=0.6,
                category="flight_analysis"
            ),
            KnowledgeTest(
                question="What was the vehicle motion state?",
                expected_keywords=["motion", "state", "vehicle"],
                min_confidence=0.6,
                category="flight_analysis"
            )
        ]

    async def validate_px4_knowledge(self) -> KnowledgeReport:
        """Validate PX4 knowledge completeness"""
        print("🔍 Validating PX4 Knowledge...")
        
        # Try to import PX4Expert
        try:
            from modules.experts.px4_expert import PX4Expert
            expert = PX4Expert()
        except ImportError as e:
            return KnowledgeReport(
                total_tests=len(self.px4_tests),
                passed_tests=0,
                failed_tests=len(self.px4_tests),
                knowledge_completeness=0.0,
                missing_knowledge=["PX4Expert not found"],
                recommendations=["Implement PX4Expert first"]
            )

        passed = 0
        failed = 0
        missing_knowledge = []

        for test in self.px4_tests:
            try:
                # Try to get response from expert
                response = await expert.answer_with_confidence(test.question, {})
                
                # Check if response contains expected keywords
                answer_lower = response.answer.lower()
                keywords_found = sum(1 for keyword in test.expected_keywords 
                                   if keyword.lower() in answer_lower)
                
                if keywords_found >= len(test.expected_keywords) * 0.5 and response.overall_confidence >= test.min_confidence:
                    print(f"✅ {test.category}: {test.question}")
                    passed += 1
                else:
                    print(f"❌ {test.category}: {test.question}")
                    print(f"   Expected: {test.expected_keywords}")
                    print(f"   Got: {response.answer[:100]}...")
                    print(f"   Confidence: {response.overall_confidence}")
                    failed += 1
                    missing_knowledge.append(f"{test.category}: {test.question}")
                    
            except Exception as e:
                print(f"❌ {test.category}: {test.question} - Error: {e}")
                failed += 1
                missing_knowledge.append(f"{test.category}: {test.question}")

        completeness = (passed / len(self.px4_tests)) * 100
        
        recommendations = []
        if completeness < 80:
            recommendations.append("PX4 knowledge base is incomplete - implement missing knowledge")
        if "navigation" in [test.category for test in self.px4_tests if test.question in missing_knowledge]:
            recommendations.append("Navigation state knowledge is missing")
        if "parameters" in [test.category for test in self.px4_tests if test.question in missing_knowledge]:
            recommendations.append("Parameter knowledge is missing")

        return KnowledgeReport(
            total_tests=len(self.px4_tests),
            passed_tests=passed,
            failed_tests=failed,
            knowledge_completeness=completeness,
            missing_knowledge=missing_knowledge,
            recommendations=recommendations
        )

    async def validate_flight_knowledge(self) -> KnowledgeReport:
        """Validate flight data analysis knowledge"""
        print("🔍 Validating Flight Knowledge...")
        
        # Try to import LogExpert
        try:
            from modules.experts.log_expert import LogExpert
            # Note: This would need a BaseLogParserModule instance
            print("⚠️  LogExpert found but needs BaseLogParserModule for testing")
            return KnowledgeReport(
                total_tests=len(self.flight_tests),
                passed_tests=0,
                failed_tests=len(self.flight_tests),
                knowledge_completeness=0.0,
                missing_knowledge=["LogExpert needs BaseLogParserModule for testing"],
                recommendations=["Load flight data and test LogExpert functionality"]
            )
        except ImportError:
            return KnowledgeReport(
                total_tests=len(self.flight_tests),
                passed_tests=0,
                failed_tests=len(self.flight_tests),
                knowledge_completeness=0.0,
                missing_knowledge=["LogExpert not implemented"],
                recommendations=["Implement LogExpert first"]
            )

    async def generate_full_report(self) -> None:
        """Generate comprehensive knowledge validation report"""
        print("🚀 Starting Knowledge Validation...")
        print("=" * 50)
        
        px4_report = await self.validate_px4_knowledge()
        flight_report = await self.validate_flight_knowledge()
        
        print("\n" + "=" * 50)
        print("📊 KNOWLEDGE VALIDATION REPORT")
        print("=" * 50)
        
        print(f"\n🔧 PX4 Knowledge:")
        print(f"   Tests: {px4_report.passed_tests}/{px4_report.total_tests} passed")
        print(f"   Completeness: {px4_report.knowledge_completeness:.1f}%")
        
        print(f"\n✈️  Flight Knowledge:")
        print(f"   Tests: {flight_report.passed_tests}/{flight_report.total_tests} passed")
        print(f"   Completeness: {flight_report.knowledge_completeness:.1f}%")
        
        overall_completeness = ((px4_report.passed_tests + flight_report.passed_tests) / 
                               (px4_report.total_tests + flight_report.total_tests)) * 100
        
        print(f"\n📈 Overall Knowledge Completeness: {overall_completeness:.1f}%")
        
        if overall_completeness < 80:
            print(f"\n🚨 CRITICAL: Knowledge completeness below 80%")
            print(f"   This system is NOT ready for production")
            print(f"   Focus on implementing missing knowledge before adding features")
        
        print(f"\n📋 Missing Knowledge:")
        for item in px4_report.missing_knowledge + flight_report.missing_knowledge:
            print(f"   - {item}")
        
        print(f"\n💡 Recommendations:")
        for rec in px4_report.recommendations + flight_report.recommendations:
            print(f"   - {rec}")
        
        print(f"\n" + "=" * 50)
        
        # Return exit code for CI/CD
        if overall_completeness < 80:
            sys.exit(1)
        else:
            print("✅ Knowledge validation passed!")
            sys.exit(0)

async def main():
    validator = KnowledgeValidator()
    await validator.generate_full_report()

if __name__ == "__main__":
    asyncio.run(main()) 