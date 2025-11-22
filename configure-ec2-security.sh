#!/bin/bash

###############################################################################
# EC2 Security Configuration Script
# Configures security settings for the AI Questionnaire Assistant
###############################################################################

set -e

echo "=========================================="
echo "EC2 Security Configuration"
echo "=========================================="
echo ""

# Check if running on EC2
echo "Checking if running on EC2 instance..."
if ! curl -s -m 2 http://169.254.169.254/latest/meta-data/instance-id > /dev/null 2>&1; then
    echo "WARNING: Not running on EC2 instance"
    echo "This script is designed for EC2 instances only"
    exit 1
fi
echo "Running on EC2 ✓"
echo ""

# Get instance metadata using IMDSv2
echo "Getting instance metadata (IMDSv2)..."
TOKEN=$(curl -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" -s)
INSTANCE_ID=$(curl -H "X-aws-ec2-metadata-token: $TOKEN" -s http://169.254.169.254/latest/meta-data/instance-id)
REGION=$(curl -H "X-aws-ec2-metadata-token: $TOKEN" -s http://169.254.169.254/latest/meta-data/placement/region)

echo "Instance ID: $INSTANCE_ID"
echo "Region: $REGION"
echo ""

# Configure IMDSv2 (require tokens)
echo "Configuring instance to require IMDSv2..."
if command -v aws &> /dev/null; then
    aws ec2 modify-instance-metadata-options \
        --instance-id "$INSTANCE_ID" \
        --http-tokens required \
        --http-put-response-hop-limit 1 \
        --region "$REGION" 2>/dev/null || echo "Note: Requires AWS CLI with proper IAM permissions"
else
    echo "AWS CLI not installed. Please install and configure:"
    echo "  sudo apt-get install awscli"
    echo "  aws configure"
fi
echo ""

# Get current security group
echo "Getting security group information..."
if command -v aws &> /dev/null; then
    SG_ID=$(aws ec2 describe-instances \
        --instance-ids "$INSTANCE_ID" \
        --region "$REGION" \
        --query 'Reservations[0].Instances[0].SecurityGroups[0].GroupId' \
        --output text 2>/dev/null || echo "")
    
    if [ -n "$SG_ID" ]; then
        echo "Security Group ID: $SG_ID"
        echo ""
        
        echo "Current Security Group Rules:"
        aws ec2 describe-security-groups \
            --group-ids "$SG_ID" \
            --region "$REGION" \
            --query 'SecurityGroups[0].IpPermissions[].[IpProtocol,FromPort,ToPort,IpRanges[0].CidrIp]' \
            --output table 2>/dev/null || echo "Unable to retrieve rules"
        echo ""
        
        # Prompt for security group configuration
        echo "=========================================="
        echo "SECURITY GROUP CONFIGURATION REQUIRED"
        echo "=========================================="
        echo ""
        echo "For secure operation, configure your security group to:"
        echo ""
        echo "INBOUND RULES:"
        echo "  1. Port 3000 (Frontend) - Allow from 0.0.0.0/0 or specific IPs"
        echo "  2. Port 22 (SSH) - Allow from YOUR IP ONLY"
        echo "  3. Port 8000 (Backend) - DENY from internet (remove if exists)"
        echo "  4. Port 11434 (Ollama) - DENY from internet (remove if exists)"
        echo ""
        echo "Would you like to apply recommended security group rules? (y/n)"
        read -p "WARNING: This will modify your security group: " -n 1 -r
        echo
        
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            # Get current public IP
            MY_IP=$(curl -s https://checkip.amazonaws.com)
            echo "Your public IP: $MY_IP"
            echo ""
            
            # Remove insecure rules
            echo "Removing insecure rules (ports 8000, 11434)..."
            aws ec2 revoke-security-group-ingress \
                --group-id "$SG_ID" \
                --protocol tcp \
                --port 8000 \
                --cidr 0.0.0.0/0 \
                --region "$REGION" 2>/dev/null || echo "Port 8000 rule not found (OK)"
            
            aws ec2 revoke-security-group-ingress \
                --group-id "$SG_ID" \
                --protocol tcp \
                --port 11434 \
                --cidr 0.0.0.0/0 \
                --region "$REGION" 2>/dev/null || echo "Port 11434 rule not found (OK)"
            
            # Add secure rules
            echo "Adding secure rules..."
            
            # Frontend (port 3000) - allow from anywhere
            aws ec2 authorize-security-group-ingress \
                --group-id "$SG_ID" \
                --protocol tcp \
                --port 3000 \
                --cidr 0.0.0.0/0 \
                --region "$REGION" 2>/dev/null || echo "Port 3000 rule already exists"
            
            # SSH (port 22) - restrict to your IP
            aws ec2 authorize-security-group-ingress \
                --group-id "$SG_ID" \
                --protocol tcp \
                --port 22 \
                --cidr "${MY_IP}/32" \
                --region "$REGION" 2>/dev/null || echo "SSH rule already exists"
            
            echo ""
            echo "Security group configured ✓"
        else
            echo "Skipped security group configuration"
            echo "Please configure manually via AWS Console"
        fi
    fi
fi
echo ""

# Configure firewall (ufw)
echo "Configuring firewall (ufw)..."
if command -v ufw &> /dev/null; then
    # Enable ufw if not already enabled
    sudo ufw --force enable
    
    # Default policies
    sudo ufw default deny incoming
    sudo ufw default allow outgoing
    
    # Allow SSH
    sudo ufw allow 22/tcp
    
    # Allow frontend only
    sudo ufw allow 3000/tcp
    
    # Deny backend and ollama from external access
    sudo ufw deny 8000/tcp
    sudo ufw deny 11434/tcp
    
    echo "Firewall configured ✓"
    sudo ufw status
else
    echo "ufw not installed. Installing..."
    sudo apt-get update && sudo apt-get install -y ufw
    echo "Please run this script again to configure firewall"
fi
echo ""

# Disable unnecessary services
echo "Checking for unnecessary services..."
for service in avahi-daemon cups bluetooth; do
    if systemctl is-active --quiet "$service" 2>/dev/null; then
        echo "Disabling $service..."
        sudo systemctl stop "$service"
        sudo systemctl disable "$service"
    fi
done
echo ""

# Configure fail2ban for SSH protection
echo "Configuring fail2ban for SSH protection..."
if ! command -v fail2ban-client &> /dev/null; then
    echo "Installing fail2ban..."
    sudo apt-get update && sudo apt-get install -y fail2ban
fi

sudo systemctl enable fail2ban
sudo systemctl start fail2ban
echo "fail2ban configured ✓"
echo ""

# Set up automatic security updates
echo "Configuring automatic security updates..."
if ! dpkg -l | grep -q unattended-upgrades; then
    sudo apt-get update && sudo apt-get install -y unattended-upgrades
fi

sudo dpkg-reconfigure -plow unattended-upgrades
echo "Automatic security updates configured ✓"
echo ""

echo "=========================================="
echo "Security Configuration Complete!"
echo "=========================================="
echo ""
echo "Summary:"
echo "  ✓ IMDSv2 configuration applied"
echo "  ✓ Firewall configured (ufw)"
echo "  ✓ SSH protection enabled (fail2ban)"
echo "  ✓ Automatic security updates enabled"
echo "  ✓ Unnecessary services disabled"
echo ""
echo "Next Steps:"
echo "  1. Verify security group rules in AWS Console"
echo "  2. Test frontend access: http://<public-ip>:3000"
echo "  3. Verify backend is NOT accessible: http://<public-ip>:8000"
echo "  4. Monitor logs: docker compose logs -f"
echo ""
echo "=========================================="
