# Contributing to Cold Email Generator Agent

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## 🚀 Getting Started

### Prerequisites

- Python 3.10 or higher
- Docker (for deployment)
- AWS Account with Bedrock access
- Gmail account with App Password
- Apify account (optional, for web scraping)

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd cold-email-generator-agent
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

5. **Run the application**
   ```bash
   streamlit run main.py
   ```

## 📝 Development Guidelines

### Code Style

- Follow PEP 8 style guide
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused and small
- Use type hints where appropriate

### Project Structure

```
cold-email-generator-agent/
├── main.py                 # Main Streamlit application
├── bedrock_client.py       # AWS Bedrock integration
├── mail_sync.py           # Gmail IMAP/SMTP operations
├── company.py             # Web scraping with Apify
├── requirements.txt       # Python dependencies
└── data/                  # Runtime data (gitignored)
```

### Making Changes

1. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes**
   - Write clean, documented code
   - Test your changes locally
   - Ensure no sensitive data is committed

3. **Test thoroughly**
   - Test all affected features
   - Check for errors in logs
   - Verify UI works correctly

4. **Commit your changes**
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   ```

5. **Push and create PR**
   ```bash
   git push origin feature/your-feature-name
   ```

### Commit Message Format

Use conventional commits:

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `style:` Code style changes (formatting)
- `refactor:` Code refactoring
- `test:` Adding tests
- `chore:` Maintenance tasks

Examples:
```
feat: add delete functionality for inbox conversations
fix: resolve Bedrock API throttling issue
docs: update README with deployment instructions
```

## 🧪 Testing

### Manual Testing Checklist

- [ ] Application starts without errors
- [ ] Can upload CSV and generate drafts
- [ ] Gmail sync works correctly
- [ ] Bedrock LLM generates emails
- [ ] Delete functionality works
- [ ] Follow-up sequences execute
- [ ] Knowledge base replies are accurate

### Testing New Features

1. Test locally with `streamlit run main.py`
2. Check browser console for errors
3. Verify logs for warnings/errors
4. Test edge cases and error handling

## 🐛 Reporting Issues

### Bug Reports

Include:
- Clear description of the issue
- Steps to reproduce
- Expected vs actual behavior
- Error messages/logs
- Environment details (OS, Python version)

### Feature Requests

Include:
- Clear description of the feature
- Use case and benefits
- Proposed implementation (optional)

## 🔒 Security

### Sensitive Data

**Never commit:**
- `.env` files
- AWS credentials
- API keys
- Email passwords
- User data
- CSV files with real contact information

### Best Practices

- Use `.env.example` for documentation
- Keep credentials in `.env` (gitignored)
- Use environment variables for all secrets
- Review changes before committing
- Use `git diff` to check for sensitive data

## 📦 Deployment

### Testing Deployment

1. **Build Docker image locally**
   ```bash
   docker build -t email-assistant:test .
   docker run -p 8080:8080 --env-file .env email-assistant:test
   ```

2. **Test in browser**
   - Visit http://localhost:8080
   - Test all features
   - Check logs for errors

### Deploying to AWS

See [DEPLOY_BEANSTALK_QUICK.md](DEPLOY_BEANSTALK_QUICK.md) for deployment instructions.

## 🎯 Areas for Contribution

### High Priority

- [ ] Add unit tests
- [ ] Improve error handling
- [ ] Add bulk delete functionality
- [ ] Implement email templates
- [ ] Add A/B testing for subject lines

### Medium Priority

- [ ] Add more LLM providers
- [ ] Improve UI/UX
- [ ] Add analytics dashboard
- [ ] Implement email scheduling
- [ ] Add CRM integrations

### Low Priority

- [ ] Add dark mode
- [ ] Internationalization (i18n)
- [ ] Mobile responsive design
- [ ] Export/import functionality

## 📚 Resources

### Documentation

- [AWS Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Gmail API Documentation](https://developers.google.com/gmail/api)
- [Apify Documentation](https://docs.apify.com/)

### Project Documentation

- [README.md](README.md) - Project overview
- [PROJECT_STORY.md](PROJECT_STORY.md) - Hackathon submission
- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) - File organization

## 💬 Communication

### Questions?

- Open an issue for questions
- Check existing issues first
- Be respectful and constructive

### Code Review

- Be open to feedback
- Respond to review comments
- Make requested changes promptly
- Ask questions if unclear

## 📄 License

By contributing, you agree that your contributions will be licensed under the same license as the project.

## 🙏 Thank You!

Your contributions make this project better for everyone. We appreciate your time and effort!

---

**Happy Coding!** 🚀
