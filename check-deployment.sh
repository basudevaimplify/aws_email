#!/bin/bash

echo "🔍 Checking Elastic Beanstalk Deployment Status"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Get environment status
echo "📊 Environment Status:"
aws elasticbeanstalk describe-environments \
  --environment-names Email-assistant-env \
  --region us-east-1 \
  --query 'Environments[0].[Status,Health,HealthStatus,VersionLabel]' \
  --output table

echo ""
echo "📋 Recent Events (last 5):"
aws elasticbeanstalk describe-events \
  --environment-name Email-assistant-env \
  --region us-east-1 \
  --max-items 5 \
  --query 'Events[*].[EventDate,Severity,Message]' \
  --output table

echo ""
echo "🌐 Application URL:"
aws elasticbeanstalk describe-environments \
  --environment-names Email-assistant-env \
  --region us-east-1 \
  --query 'Environments[0].CNAME' \
  --output text

echo ""
echo "💡 To watch deployment in real-time, run:"
echo "   watch -n 5 ./check-deployment.sh"
