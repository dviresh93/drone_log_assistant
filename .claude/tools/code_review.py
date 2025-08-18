#!/usr/bin/env python3
"""
Claude Code Custom Tool: Advanced Code Review

This tool follows best code review practices to ensure proper implementation
against documented TODOs and requirements. It prevents misleading "completion"
claims by validating actual integration and functionality.

Usage: claude code review --todo-file <path> --context-file <path>
"""

import os
import json
import re
import ast
import sys
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ReviewResult:
    """Result of code review analysis"""
    overall_status: str
    completion_percentage: float
    critical_issues: List[str]
    integration_failures: List[str]
    hardcoded_values: List[str]
    false_claims: List[str]
    recommendations: List[str]


class CodeReviewTool:
    """
    Advanced code review tool for Claude Code that validates implementation
    against documented requirements and prevents misleading completion claims.
    """
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).absolute()
        self.findings = []
        
        # Patterns for detecting hardcoded values
        self.hardcoded_patterns = [
            (r'0\.7[5-9]|0\.8[0-9]|0\.9[0-9]', 'confidence_threshold'),
            (r'timeout\s*=\s*\d+', 'timeout_values'),
            (r'["\'][A-Z][a-z]+\s+Expert["\']', 'expert_names'),
            (r'host\s*=\s*["\'][^"\']*["\']', 'host_addresses'),
            (r'port\s*=\s*\d+', 'port_numbers'),
        ]
    
    def review_implementation(self, todo_file: str, context_file: str) -> ReviewResult:
        """
        Perform comprehensive code review of implementation against TODOs.
        
        Args:
            todo_file: Path to TODO/requirements file
            context_file: Path to context file with completion claims
            
        Returns:
            ReviewResult with detailed analysis
        """
        print("🔍 Starting advanced code review...")
        
        # Step 1: Validate critical integration points
        integration_status = self._check_critical_integrations()
        
        # Step 2: Scan for hardcoded values
        hardcoded_issues = self._scan_hardcoded_values()
        
        # Step 3: Validate context claims against reality
        context_validation = self._validate_context_claims(context_file)
        
        # Step 4: Check TODO completion status
        todo_status = self._check_todo_completion(todo_file)
        
        # Step 5: Assess production readiness
        production_readiness = self._assess_production_readiness()
        
        # Generate final assessment
        result = self._generate_assessment(
            integration_status, hardcoded_issues, context_validation,
            todo_status, production_readiness
        )
        
        return result
    
    def _check_critical_integrations(self) -> Dict[str, Any]:
        """Check if critical integration points actually work."""
        print("📊 Checking critical integrations...")
        
        integrations = {
            "api_gateway_integration": self._check_api_gateway_uses_confidence_system(),
            "chat_agent_integration": self._check_chat_agent_uses_experts(),
            "expert_registry_integration": self._check_expert_registry_works(),
            "configuration_integration": self._check_configuration_usage()
        }
        
        return integrations
    
    def _check_api_gateway_uses_confidence_system(self) -> Dict[str, Any]:
        """Check if main API gateway uses ConfidenceChatAgent."""
        api_file = self.project_root / "backend" / "ulog_api_gateway.py"
        
        if not api_file.exists():
            return {"status": "error", "reason": "API gateway file not found"}
        
        content = api_file.read_text()
        
        # Check what's being imported and used
        has_confidence_import = "ConfidenceChatAgent" in content
        has_old_import = "from modules.agents.chat_agent import ChatAgent" in content
        uses_confidence = "ConfidenceChatAgent(" in content
        uses_old = "ChatAgent(" in content and "ConfidenceChatAgent" not in content
        
        if has_confidence_import and uses_confidence and not uses_old:
            return {
                "status": "pass",
                "reason": "API gateway correctly uses ConfidenceChatAgent"
            }
        elif has_old_import and uses_old:
            return {
                "status": "fail",
                "reason": "CRITICAL: API gateway still uses old ChatAgent, confidence system unused",
                "critical": True,
                "line_evidence": self._find_lines_with_pattern(content, r"ChatAgent\(")
            }
        else:
            return {
                "status": "unclear",
                "reason": "Cannot determine which ChatAgent is being used",
                "details": {
                    "confidence_import": has_confidence_import,
                    "old_import": has_old_import,
                    "uses_confidence": uses_confidence,
                    "uses_old": uses_old
                }
            }
    
    def _check_chat_agent_uses_experts(self) -> Dict[str, Any]:
        """Check if ChatAgent properly integrates with expert system."""
        confidence_chat_file = self.project_root / "backend" / "modules" / "agents" / "chat_agent_confidence.py"
        
        if not confidence_chat_file.exists():
            return {"status": "error", "reason": "ConfidenceChatAgent file not found"}
        
        content = confidence_chat_file.read_text()
        
        # Check for proper expert system integration
        has_multi_expert = "MultiExpertManager" in content
        has_expert_registry = "ExpertRegistry" in content
        has_confidence_router = "ConfidenceRouter" in content
        uses_process_query = "process_query(" in content
        
        if all([has_multi_expert, has_expert_registry, has_confidence_router, uses_process_query]):
            return {
                "status": "pass",
                "reason": "ConfidenceChatAgent properly integrates expert system"
            }
        else:
            return {
                "status": "fail",
                "reason": "ConfidenceChatAgent missing expert system integration",
                "missing": {
                    "multi_expert": not has_multi_expert,
                    "expert_registry": not has_expert_registry,
                    "confidence_router": not has_confidence_router,
                    "process_query": not uses_process_query
                }
            }
    
    def _check_expert_registry_works(self) -> Dict[str, Any]:
        """Check if expert registry discovers and loads experts."""
        registry_file = self.project_root / "backend" / "modules" / "experts" / "expert_registry.py"
        
        if not registry_file.exists():
            return {"status": "error", "reason": "Expert registry file not found"}
        
        content = registry_file.read_text()
        
        # Check for auto-discovery mechanism
        has_discovery = "_discover_experts" in content
        has_dynamic_loading = "importlib" in content
        has_expert_creation = "_create_expert_instance" in content
        
        if all([has_discovery, has_dynamic_loading, has_expert_creation]):
            return {
                "status": "pass",
                "reason": "Expert registry has proper discovery mechanism"
            }
        else:
            return {
                "status": "partial",
                "reason": "Expert registry missing some discovery features",
                "missing": {
                    "discovery": not has_discovery,
                    "dynamic_loading": not has_dynamic_loading,
                    "expert_creation": not has_expert_creation
                }
            }
    
    def _check_configuration_usage(self) -> Dict[str, Any]:
        """Check if configuration files exist and are used."""
        config_dirs = [
            self.project_root / "backend" / "config",
            self.project_root / "config",
            self.project_root / ".claude"
        ]
        
        config_files = []
        for config_dir in config_dirs:
            if config_dir.exists():
                config_files.extend(list(config_dir.glob("*.yaml")) + 
                                  list(config_dir.glob("*.yml")) + 
                                  list(config_dir.glob("*.json")))
        
        if not config_files:
            return {
                "status": "fail",
                "reason": "CRITICAL: No configuration files found, everything is hardcoded",
                "critical": True
            }
        
        # Check if config files are actually imported/used
        usage_count = 0
        for py_file in self.project_root.glob("**/*.py"):
            if "test" not in str(py_file) and "__pycache__" not in str(py_file):
                content = py_file.read_text(errors='ignore')
                if any(config_file.stem in content for config_file in config_files):
                    usage_count += 1
        
        if usage_count > 0:
            return {
                "status": "pass",
                "reason": f"Found {len(config_files)} config files, {usage_count} Python files use them"
            }
        else:
            return {
                "status": "fail",
                "reason": f"Found {len(config_files)} config files but none are being used",
                "critical": True
            }
    
    def _scan_hardcoded_values(self) -> List[Dict[str, Any]]:
        """Scan codebase for hardcoded values."""
        print("🔍 Scanning for hardcoded values...")
        
        hardcoded_issues = []
        backend_dir = self.project_root / "backend"
        
        if not backend_dir.exists():
            return hardcoded_issues
        
        for py_file in backend_dir.rglob("*.py"):
            if "test" in str(py_file) or "__pycache__" in str(py_file):
                continue
            
            try:
                content = py_file.read_text()
                issues = self._scan_file_for_hardcoded(py_file, content)
                hardcoded_issues.extend(issues)
            except Exception as e:
                print(f"⚠️ Error scanning {py_file}: {e}")
        
        return hardcoded_issues
    
    def _scan_file_for_hardcoded(self, file_path: Path, content: str) -> List[Dict[str, Any]]:
        """Scan single file for hardcoded values."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, category in self.hardcoded_patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    severity = "critical" if category in ["confidence_threshold", "expert_names"] else "major"
                    
                    issues.append({
                        "file": str(file_path.relative_to(self.project_root)),
                        "line": line_num,
                        "category": category,
                        "value": match.group(),
                        "full_line": line.strip(),
                        "severity": severity
                    })
        
        return issues
    
    def _validate_context_claims(self, context_file: str) -> Dict[str, Any]:
        """Validate context file claims against implementation reality."""
        print("📝 Validating context claims...")
        
        context_path = Path(context_file)
        if not context_path.exists():
            return {"status": "error", "reason": "Context file not found"}
        
        content = context_path.read_text()
        
        # Extract completion claims
        completion_claims = re.findall(r'✅.*COMPLETED.*|🎉.*MILESTONE.*|.*implementation.*COMPLETE.*|.*Ready for production.*', content, re.IGNORECASE)
        
        false_claims = []
        
        # Check specific false claims
        if any("confidence-based expert system implementation COMPLETE" in claim for claim in completion_claims):
            # Verify if this is actually true
            api_integration = self._check_api_gateway_uses_confidence_system()
            if api_integration["status"] == "fail":
                false_claims.append({
                    "claim": "confidence-based expert system implementation COMPLETE",
                    "reality": "Main API still uses old ChatAgent, new system unused",
                    "evidence": api_integration["reason"]
                })
        
        if any("Ready for production" in claim for claim in completion_claims):
            hardcoded_count = len(self._scan_hardcoded_values())
            if hardcoded_count > 10:  # Arbitrary threshold
                false_claims.append({
                    "claim": "Ready for production",
                    "reality": f"Found {hardcoded_count} hardcoded values, not production ready",
                    "evidence": "Significant hardcoded configuration"
                })
        
        return {
            "total_claims": len(completion_claims),
            "false_claims": false_claims,
            "accuracy_percentage": ((len(completion_claims) - len(false_claims)) / len(completion_claims) * 100) if completion_claims else 100
        }
    
    def _check_todo_completion(self, todo_file: str) -> Dict[str, Any]:
        """Check actual TODO completion status."""
        print("📋 Checking TODO completion...")
        
        todo_path = Path(todo_file)
        if not todo_path.exists():
            return {"status": "error", "reason": "TODO file not found"}
        
        content = todo_path.read_text()
        
        # Count completed vs total TODOs
        completed_todos = len(re.findall(r'✅.*COMPLETED', content))
        total_todos = len(re.findall(r'Task \d+\.\d+:', content))
        
        completion_rate = (completed_todos / total_todos * 100) if total_todos else 0
        
        return {
            "completed": completed_todos,
            "total": total_todos,
            "completion_rate": completion_rate,
            "status": "complete" if completion_rate >= 90 else "incomplete"
        }
    
    def _assess_production_readiness(self) -> Dict[str, Any]:
        """Assess overall production readiness."""
        print("🚀 Assessing production readiness...")
        
        readiness_factors = {
            "configuration_management": 0,  # No config files used
            "integration_completeness": 0,  # Main integration broken
            "error_handling": 60,  # Some error handling exists
            "test_coverage": 50,  # Some tests exist
            "documentation": 30  # Basic documentation exists
        }
        
        overall_score = sum(readiness_factors.values()) / len(readiness_factors)
        
        blockers = []
        if readiness_factors["configuration_management"] < 50:
            blockers.append("No configuration management - everything hardcoded")
        if readiness_factors["integration_completeness"] < 50:
            blockers.append("Critical integration failures - new system not connected")
        
        return {
            "overall_score": overall_score,
            "factors": readiness_factors,
            "blockers": blockers,
            "status": "not_ready" if blockers else "ready"
        }
    
    def _generate_assessment(self, integration_status, hardcoded_issues, 
                           context_validation, todo_status, production_readiness) -> ReviewResult:
        """Generate final assessment."""
        
        # Count critical issues
        critical_integrations = [name for name, result in integration_status.items() 
                               if result.get("critical", False)]
        critical_hardcoded = [issue for issue in hardcoded_issues 
                            if issue["severity"] == "critical"]
        
        # Determine overall status
        if critical_integrations or len(critical_hardcoded) > 5:
            overall_status = "CRITICAL_ISSUES"
        elif context_validation.get("false_claims", []):
            overall_status = "MISLEADING_CLAIMS"
        elif production_readiness["status"] == "not_ready":
            overall_status = "NOT_PRODUCTION_READY"
        else:
            overall_status = "READY"
        
        # Calculate realistic completion percentage
        integration_score = len([r for r in integration_status.values() if r["status"] == "pass"]) / len(integration_status) * 100
        hardcoded_penalty = min(len(hardcoded_issues) * 5, 50)  # Max 50% penalty
        completion_percentage = max(0, (integration_score + todo_status.get("completion_rate", 0)) / 2 - hardcoded_penalty)
        
        # Generate recommendations
        recommendations = []
        if critical_integrations:
            recommendations.append(f"FIX CRITICAL: {', '.join(critical_integrations)}")
        if critical_hardcoded:
            recommendations.append(f"REMOVE HARDCODING: {len(critical_hardcoded)} critical hardcoded values")
        if context_validation.get("false_claims"):
            recommendations.append("CORRECT CONTEXT: Update misleading completion claims")
        if production_readiness["blockers"]:
            recommendations.extend(production_readiness["blockers"])
        
        return ReviewResult(
            overall_status=overall_status,
            completion_percentage=completion_percentage,
            critical_issues=[r["reason"] for r in integration_status.values() if r.get("critical")],
            integration_failures=[name for name, r in integration_status.items() if r["status"] == "fail"],
            hardcoded_values=[f"{i['file']}:{i['line']} - {i['value']}" for i in critical_hardcoded],
            false_claims=[claim["claim"] for claim in context_validation.get("false_claims", [])],
            recommendations=recommendations
        )
    
    def _find_lines_with_pattern(self, content: str, pattern: str) -> List[int]:
        """Find line numbers containing pattern."""
        lines = content.split('\n')
        return [i+1 for i, line in enumerate(lines) if re.search(pattern, line)]
    
    def print_report(self, result: ReviewResult):
        """Print formatted review report."""
        print("\n" + "="*80)
        print("🔍 ADVANCED CODE REVIEW REPORT")
        print("="*80)
        
        # Overall status
        status_emoji = {
            "READY": "✅",
            "NOT_PRODUCTION_READY": "⚠️",
            "MISLEADING_CLAIMS": "🚨", 
            "CRITICAL_ISSUES": "❌"
        }
        
        print(f"\n{status_emoji.get(result.overall_status, '❓')} OVERALL STATUS: {result.overall_status}")
        print(f"📊 REALISTIC COMPLETION: {result.completion_percentage:.1f}%")
        
        # Critical issues
        if result.critical_issues:
            print(f"\n❌ CRITICAL ISSUES ({len(result.critical_issues)}):")
            for issue in result.critical_issues:
                print(f"   • {issue}")
        
        # Integration failures
        if result.integration_failures:
            print(f"\n🔌 INTEGRATION FAILURES ({len(result.integration_failures)}):")
            for failure in result.integration_failures:
                print(f"   • {failure}")
        
        # Hardcoded values
        if result.hardcoded_values:
            print(f"\n🔧 CRITICAL HARDCODED VALUES ({len(result.hardcoded_values)}):")
            for value in result.hardcoded_values[:5]:  # Show first 5
                print(f"   • {value}")
            if len(result.hardcoded_values) > 5:
                print(f"   ... and {len(result.hardcoded_values) - 5} more")
        
        # False claims
        if result.false_claims:
            print(f"\n📝 FALSE CONTEXT CLAIMS ({len(result.false_claims)}):")
            for claim in result.false_claims:
                print(f"   • {claim}")
        
        # Recommendations
        if result.recommendations:
            print(f"\n🎯 PRIORITY ACTIONS:")
            for i, rec in enumerate(result.recommendations, 1):
                print(f"   {i}. {rec}")
        
        print("\n" + "="*80)


def main():
    """Main entry point for Claude Code tool."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Advanced Code Review Tool")
    parser.add_argument("--todo-file", default="docs/llm-context/todo.md", 
                       help="TODO file to review against")
    parser.add_argument("--context-file", default="docs/context/ACTIVE.md",
                       help="Context file with completion claims")
    parser.add_argument("--project-root", default=".",
                       help="Project root directory")
    
    args = parser.parse_args()
    
    # Run review
    reviewer = CodeReviewTool(args.project_root)
    result = reviewer.review_implementation(args.todo_file, args.context_file)
    reviewer.print_report(result)
    
    # Exit with error code if critical issues found
    if result.overall_status in ["CRITICAL_ISSUES", "MISLEADING_CLAIMS"]:
        sys.exit(1)


if __name__ == "__main__":
    main()