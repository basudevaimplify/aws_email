#!/bin/bash
set -e

echo "🚀 Deploying Cold Email Generator to AWS Elastic Beanstalk"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Configuration
AWS_REGION="us-east-1"
AWS_ACCOUNT_ID="426313057150"
ECR_REPO="email-assistant"
IMAGE_TAG="latest"
ECR_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO}"
APP_NAME="email-assistant"
ENV_NAME="Email-assistant-env"

echo "📋 Configuration:"
echo "   Region: ${AWS_REGION}"
echo "   ECR Repo: ${ECR_REPO}"
echo "   Environment: ${ENV_NAME}"
echo ""

# Step 1: Build and Push to ECR
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📦 Step 1: Building and Pushing Docker Image to ECR"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Login to ECR
echo "🔐 Logging into ECR..."
aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${ECR_URI}

# Build Docker image
echo "🔨 Building Docker image..."
docker build -t ${ECR_REPO}:${IMAGE_TAG} -f Dockerfile .

# Tag for ECR
echo "🏷️  Tagging image for ECR..."
docker tag ${ECR_REPO}:${IMAGE_TAG} ${ECR_URI}:${IMAGE_TAG}

# Push to ECR
echo "⬆️  Pushing to ECR..."
docker push ${ECR_URI}:${IMAGE_TAG}

echo ""
echo "✅ Image successfully pushed to ECR!"
echo ""

# Step 2: Deploy to Beanstalk
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Step 2: Deploying to Elastic Beanstalk"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Create deployment package
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
VERSION_LABEL="v-${TIMESTAMP}"
DEPLOY_DIR="deploy-${TIMESTAMP}"

echo "📦 Creating deployment package..."
mkdir -p ${DEPLOY_DIR}

# Copy necessary files
cp Dockerrun.aws.json ${DEPLOY_DIR}/
if [ -d ".ebextensions" ]; then
    cp -r .ebextensions ${DEPLOY_DIR}/
fi

# Create ZIP
cd ${DEPLOY_DIR}
zip -r ../deploy-${TIMESTAMP}.zip .
cd ..
DEPLOY_ZIP="deploy-${TIMESTAMP}.zip"

echo "✅ Deployment package created: ${DEPLOY_ZIP}"
echo ""

# Upload to S3 and deploy
echo "⬆️  Uploading to S3..."
S3_BUCKET="elasticbeanstalk-${AWS_REGION}-${AWS_ACCOUNT_ID}"
S3_KEY="${APP_NAME}/${DEPLOY_ZIP}"

aws s3 cp ${DEPLOY_ZIP} s3://${S3_BUCKET}/${S3_KEY}

echo "🔄 Creating application version..."
aws elasticbeanstalk create-application-version \
    --application-name ${APP_NAME} \
    --version-label ${VERSION_LABEL} \
    --source-bundle S3Bucket="${S3_BUCKET}",S3Key="${S3_KEY}" \
    --region ${AWS_REGION}

echo "🚀 Deploying to environment..."
aws elasticbeanstalk update-environment \
    --application-name ${APP_NAME} \
    --environment-name ${ENV_NAME} \
    --version-label ${VERSION_LABEL} \
    --region ${AWS_REGION}

# Cleanup
rm -rf ${DEPLOY_DIR} ${DEPLOY_ZIP}

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Deployment Initiated Successfully!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📊 Monitor deployment status:"
echo "   aws elasticbeanstalk describe-environments --environment-names ${ENV_NAME} --region ${AWS_REGION}"
echo ""
echo "🌐 Your application URL:"
echo "   http://email-assistant-env-dbreqwbkh7.us-east-1.elasticbeanstalk.com"
echo ""
echo "📋 View logs:"
echo "   aws elasticbeanstalk retrieve-environment-info --environment-name ${ENV_NAME} --info-type tail --region ${AWS_REGION}"
echo ""
echo "⏱️  Deployment typically takes 3-5 minutes..."
echo ""
echo "🎉 Done!"
