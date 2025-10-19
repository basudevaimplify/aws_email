# 🚀 Quick Deploy to AWS Elastic Beanstalk

## Prerequisites

✅ AWS CLI configured with credentials  
✅ Docker installed and running  
✅ Existing Beanstalk environment: `Email-assistant-env`

## One-Command Deploy

```bash
./deploy-beanstalk-now.sh
```

This script will:
1. Build Docker image
2. Push to ECR
3. Create deployment package
4. Deploy to Elastic Beanstalk

## What Gets Deployed

### New Features in This Update:
- ✅ Delete functionality (permanent Gmail deletion)
- ✅ Fixed Bedrock API throttling with exponential backoff
- ✅ Fixed timestamp parsing issues
- ✅ Delete buttons in all sections (Inbox, Sent, Drafts, Follow-ups)
- ✅ Improved error handling

### Application Components:
- `main.py` - Streamlit app with all features
- `bedrock_client.py` - AWS Bedrock integration
- `mail_sync.py` - Gmail IMAP/SMTP with delete functionality
- `company.py` - Apify scraping
- All dependencies in `requirements.txt`

## Environment Variables

Make sure these are set in your Beanstalk environment:

```bash
AWS_ACCESS_KEY_ID=<your-key>
AWS_SECRET_ACCESS_KEY=<your-secret>
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=us.anthropic.claude-3-5-sonnet-20241022-v2:0
SMTP_USER=<your-gmail>
SMTP_PASS=<your-gmail-app-password>
APIFY_API_KEY=<your-apify-key>
```

### Set via AWS CLI:

```bash
aws elasticbeanstalk update-environment \
  --environment-name Email-assistant-env \
  --option-settings \
    Namespace=aws:elasticbeanstalk:application:environment,OptionName=AWS_ACCESS_KEY_ID,Value=<your-key> \
    Namespace=aws:elasticbeanstalk:application:environment,OptionName=AWS_SECRET_ACCESS_KEY,Value=<your-secret> \
    Namespace=aws:elasticbeanstalk:application:environment,OptionName=BEDROCK_MODEL_ID,Value=us.anthropic.claude-3-5-sonnet-20241022-v2:0 \
    Namespace=aws:elasticbeanstalk:application:environment,OptionName=SMTP_USER,Value=<your-gmail> \
    Namespace=aws:elasticbeanstalk:application:environment,OptionName=SMTP_PASS,Value=<your-app-password> \
  --region us-east-1
```

### Or via AWS Console:

1. Go to Elastic Beanstalk Console
2. Select `email-assistant` application
3. Select `Email-assistant-env` environment
4. Click "Configuration"
5. Edit "Software" section
6. Add environment variables
7. Click "Apply"

## Monitor Deployment

### Check Status:
```bash
aws elasticbeanstalk describe-environments \
  --environment-names Email-assistant-env \
  --region us-east-1 \
  --query 'Environments[0].[EnvironmentName,Status,Health]' \
  --output table
```

### View Logs:
```bash
aws elasticbeanstalk retrieve-environment-info \
  --environment-name Email-assistant-env \
  --info-type tail \
  --region us-east-1
```

### Watch Events:
```bash
aws elasticbeanstalk describe-events \
  --environment-name Email-assistant-env \
  --region us-east-1 \
  --max-items 20
```

## Access Your Application

**URL:** http://email-assistant-env-dbreqwbkh7.us-east-1.elasticbeanstalk.com

Or get it dynamically:
```bash
aws elasticbeanstalk describe-environments \
  --environment-names Email-assistant-env \
  --region us-east-1 \
  --query 'Environments[0].CNAME' \
  --output text
```

## Deployment Timeline

- **Build & Push to ECR:** ~2-3 minutes
- **Beanstalk Deployment:** ~3-5 minutes
- **Total:** ~5-8 minutes

## Troubleshooting

### Deployment Failed?

1. **Check environment health:**
   ```bash
   aws elasticbeanstalk describe-environment-health \
     --environment-name Email-assistant-env \
     --attribute-names All \
     --region us-east-1
   ```

2. **View recent logs:**
   ```bash
   aws elasticbeanstalk request-environment-info \
     --environment-name Email-assistant-env \
     --info-type tail \
     --region us-east-1
   
   # Wait 30 seconds, then retrieve
   aws elasticbeanstalk retrieve-environment-info \
     --environment-name Email-assistant-env \
     --info-type tail \
     --region us-east-1
   ```

3. **Check Docker logs in console:**
   - Go to Beanstalk Console
   - Click "Logs" → "Request Logs" → "Last 100 Lines"

### Common Issues:

**"Image not found in ECR"**
- Verify ECR login succeeded
- Check image was pushed: `aws ecr describe-images --repository-name email-assistant --region us-east-1`

**"Environment variables not set"**
- Use the AWS Console to verify all variables are present
- Restart environment after setting variables

**"Application not responding"**
- Check health status
- Verify port 8080 is exposed
- Check security group allows inbound traffic

## Rollback

If deployment fails, rollback to previous version:

```bash
# List versions
aws elasticbeanstalk describe-application-versions \
  --application-name email-assistant \
  --region us-east-1

# Deploy previous version
aws elasticbeanstalk update-environment \
  --environment-name Email-assistant-env \
  --version-label <previous-version-label> \
  --region us-east-1
```

## Post-Deployment Checklist

- [ ] Application loads successfully
- [ ] Can access Inbox tab
- [ ] Can access Sent Mail tab
- [ ] Can access Drafts tab
- [ ] Can access Follow-ups tab
- [ ] Delete buttons work in all sections
- [ ] Gmail sync works
- [ ] Bedrock LLM generates emails
- [ ] No errors in logs

## Performance Optimization

### Current Instance: t3.medium
- 2 vCPUs
- 4 GB RAM
- Good for moderate traffic

### Scale Up if Needed:
```bash
aws elasticbeanstalk update-environment \
  --environment-name Email-assistant-env \
  --option-settings \
    Namespace=aws:autoscaling:launchconfiguration,OptionName=InstanceType,Value=t3.large \
  --region us-east-1
```

## Cost Estimate

**Monthly Cost (t3.medium, 24/7):**
- EC2 Instance: ~$30/month
- Load Balancer: ~$16/month
- Data Transfer: ~$5/month
- **Total: ~$51/month**

**Save Money:**
- Stop environment when not in use
- Use t3.small for development ($15/month)
- Set up auto-scaling to scale down during off-hours

## Support

**AWS Documentation:**
- [Elastic Beanstalk Docker](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/single-container-docker.html)
- [ECR User Guide](https://docs.aws.amazon.com/AmazonECR/latest/userguide/what-is-ecr.html)

**Logs Location:**
- `/var/log/eb-docker/containers/eb-current-app/`
- `/var/log/streamlit/`

---

## Quick Reference Commands

```bash
# Deploy
./deploy-beanstalk-now.sh

# Check status
aws elasticbeanstalk describe-environments --environment-names Email-assistant-env --region us-east-1

# View logs
aws elasticbeanstalk retrieve-environment-info --environment-name Email-assistant-env --info-type tail --region us-east-1

# Restart environment
aws elasticbeanstalk restart-app-server --environment-name Email-assistant-env --region us-east-1

# Terminate environment (careful!)
aws elasticbeanstalk terminate-environment --environment-name Email-assistant-env --region us-east-1
```

---

**Last Updated:** 2025-10-20  
**Version:** 2.0 with Delete Functionality  
**Status:** Ready to Deploy ✅
