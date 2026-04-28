# Smart Budget Advisor - Documentation Index

Welcome to the Smart Budget and Expense Advisor documentation. This directory contains comprehensive guides for installation, usage, architecture, and development.

## Quick Links

- **[Main README](../README.md)** - Project overview and quick start
- **[Installation Guide](INSTALLATION.md)** - Detailed setup instructions
- **[Usage Examples](USAGE_EXAMPLES.md)** - Practical examples and expected outputs
- **[Architecture](ARCHITECTURE.md)** - System design and components
- **[Architecture Diagrams](ARCHITECTURE_DIAGRAM.md)** - Visual system diagrams

## Documentation Structure

### Getting Started

1. **[Installation Guide](INSTALLATION.md)**
   - System requirements
   - Step-by-step installation
   - Configuration options
   - Troubleshooting common issues
   - Verification steps

2. **[Usage Examples](USAGE_EXAMPLES.md)**
   - Basic usage patterns
   - Input file formats (CSV/JSON)
   - Command-line options
   - Expected output examples
   - Common use cases
   - Troubleshooting examples

### Architecture & Design

3. **[Architecture Documentation](ARCHITECTURE.md)**
   - System overview
   - Component details
   - Data flow
   - Error handling strategy
   - Scalability considerations
   - Security considerations
   - Performance characteristics

4. **[Architecture Diagrams](ARCHITECTURE_DIAGRAM.md)**
   - System overview diagram
   - Data flow sequence
   - Agent communication flow
   - State management flow
   - Error handling flow
   - MCP tool integration
   - Monitoring and logging

### Technical Guides

5. **[MCP Tools Configuration](MCP_TOOLS.md)**
   - Available MCP tools
   - Configuration guide
   - Input/output schemas
   - Usage examples
   - Error handling
   - Testing MCP tools
   - Troubleshooting
   - Best practices

6. **[A2A Protocol Documentation](A2A_PROTOCOL.md)**
   - Protocol overview
   - Message format specifications
   - Message types (Transaction, Analysis)
   - Implementation guide
   - Message validation
   - Error handling
   - Cross-framework communication
   - Monitoring and logging
   - Best practices

## Documentation by Role

### For End Users

If you want to use the Smart Budget Advisor to analyze your finances:

1. Start with **[Installation Guide](INSTALLATION.md)** to set up the system
2. Review **[Usage Examples](USAGE_EXAMPLES.md)** for practical guidance
3. Prepare your transaction data (CSV or JSON format)
4. Run the analysis and review generated reports

**Key Documents**:
- [Installation Guide](INSTALLATION.md)
- [Usage Examples](USAGE_EXAMPLES.md)
- [Main README](../README.md)

### For Developers

If you want to understand, modify, or extend the system:

1. Read **[Architecture Documentation](ARCHITECTURE.md)** for system design
2. Review **[Architecture Diagrams](ARCHITECTURE_DIAGRAM.md)** for visual understanding
3. Study **[A2A Protocol](A2A_PROTOCOL.md)** for agent communication
4. Understand **[MCP Tools](MCP_TOOLS.md)** for external integrations
5. Review the spec documents in `.kiro/specs/smart-budget-advisor/`

**Key Documents**:
- [Architecture Documentation](ARCHITECTURE.md)
- [Architecture Diagrams](ARCHITECTURE_DIAGRAM.md)
- [A2A Protocol Documentation](A2A_PROTOCOL.md)
- [MCP Tools Configuration](MCP_TOOLS.md)
- [Requirements](../.kiro/specs/smart-budget-advisor/requirements.md)
- [Design](../.kiro/specs/smart-budget-advisor/design.md)

### For System Administrators

If you want to deploy and maintain the system:

1. Review **[Installation Guide](INSTALLATION.md)** for deployment steps
2. Study **[Architecture Documentation](ARCHITECTURE.md)** for system components
3. Configure **[MCP Tools](MCP_TOOLS.md)** for production endpoints
4. Set up monitoring using logs and callbacks
5. Review security and performance sections in architecture docs

**Key Documents**:
- [Installation Guide](INSTALLATION.md)
- [Architecture Documentation](ARCHITECTURE.md)
- [MCP Tools Configuration](MCP_TOOLS.md)

### For QA/Testers

If you want to test the system:

1. Review **[Usage Examples](USAGE_EXAMPLES.md)** for expected behavior
2. Study **[Architecture Documentation](ARCHITECTURE.md)** for test strategy
3. Review property-based tests in `tests/property/`
4. Check unit tests in `tests/unit/`
5. Run integration tests in `tests/integration/`

**Key Documents**:
- [Usage Examples](USAGE_EXAMPLES.md)
- [Architecture Documentation](ARCHITECTURE.md) (Testing Strategy section)
- [Design Document](../.kiro/specs/smart-budget-advisor/design.md) (Correctness Properties)

## Document Summaries

### Installation Guide
Complete setup instructions including system requirements, step-by-step installation, configuration, verification, and troubleshooting. Essential for first-time setup.

### Usage Examples
Practical examples showing how to use the system, including input formats, command-line options, expected outputs, and common use cases. Great for learning by example.

### Architecture Documentation
Comprehensive system design documentation covering components, data flow, error handling, scalability, security, and performance. Essential for understanding how the system works.

### Architecture Diagrams
Visual representations of system architecture, data flow, agent communication, state management, error handling, and deployment. Helpful for quick understanding of system structure.

### MCP Tools Configuration
Detailed guide for configuring and using Model Context Protocol tools including NLP categorization, visualization, and financial calculator. Essential for external integrations.

### A2A Protocol Documentation
Complete specification of the Agent-to-Agent communication protocol including message formats, validation, error handling, and cross-framework communication. Essential for understanding agent interactions.

## Specification Documents

The system was built using spec-driven development. The specification documents are located in `.kiro/specs/smart-budget-advisor/`:

- **[requirements.md](../.kiro/specs/smart-budget-advisor/requirements.md)** - Formal requirements using EARS syntax
- **[design.md](../.kiro/specs/smart-budget-advisor/design.md)** - Detailed design with correctness properties
- **[tasks.md](../.kiro/specs/smart-budget-advisor/tasks.md)** - Implementation task list

These documents provide the formal specification that the system implements.

## Additional Resources

### Sample Data

Sample transaction files are provided in the `data/` directory:
- `sample_transactions.csv` - 40 sample transactions in CSV format
- `sample_transactions.json` - 20 sample transactions in JSON format

Use these to test the system and understand expected input formats.

### Test Suite

Comprehensive tests are available in the `tests/` directory:
- `tests/unit/` - Unit tests for individual components
- `tests/property/` - Property-based tests using Hypothesis
- `tests/integration/` - End-to-end integration tests

Run tests with: `pytest`

### Configuration Files

Configuration is managed through:
- `config/config.py` - Main configuration settings
- `config/logging_config.py` - Logging configuration
- `.env` - Environment variables (create from template)

### Logs

Application logs are stored in the `logs/` directory:
- `smart_budget_advisor.log` - Main application log
- `agent_activities.log` - Agent execution tracking
- `errors.log` - Error details

## Getting Help

### Common Questions

**Q: How do I format my transaction data?**
A: See [Usage Examples](USAGE_EXAMPLES.md#input-file-examples) for CSV and JSON format specifications.

**Q: What if I get validation errors?**
A: Check [Usage Examples](USAGE_EXAMPLES.md#troubleshooting-examples) for common validation issues and solutions.

**Q: How do I configure MCP tools?**
A: See [MCP Tools Configuration](MCP_TOOLS.md#mcp-tool-setup) for setup instructions.

**Q: How do agents communicate?**
A: See [A2A Protocol Documentation](A2A_PROTOCOL.md) for complete protocol specification.

**Q: How can I extend the system?**
A: Review [Architecture Documentation](ARCHITECTURE.md) and the spec documents to understand the system design.

### Troubleshooting

1. **Installation Issues**: See [Installation Guide - Troubleshooting](INSTALLATION.md#troubleshooting)
2. **Usage Issues**: See [Usage Examples - Troubleshooting](USAGE_EXAMPLES.md#troubleshooting-examples)
3. **MCP Tool Issues**: See [MCP Tools - Troubleshooting](MCP_TOOLS.md#troubleshooting)
4. **A2A Protocol Issues**: See [A2A Protocol - Troubleshooting](A2A_PROTOCOL.md#troubleshooting)

### Support

For additional help:
- Review relevant documentation sections
- Check log files in `logs/` directory
- Run with `--verbose` flag for detailed output
- Review test cases for expected behavior
- Check specification documents for requirements

## Contributing to Documentation

When updating documentation:

1. Keep examples practical and tested
2. Include expected outputs
3. Update diagrams when architecture changes
4. Cross-reference related documents
5. Maintain consistent formatting
6. Test all code examples
7. Update this index when adding new documents

## Document Versions

All documentation reflects version 1.0.0 of the Smart Budget Advisor system.

Last updated: January 2024

---

**Navigation**:
- [← Back to Main README](../README.md)
- [Installation Guide →](INSTALLATION.md)
- [Usage Examples →](USAGE_EXAMPLES.md)
- [Architecture →](ARCHITECTURE.md)
