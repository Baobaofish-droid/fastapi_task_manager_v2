#!/bin/bash
# Install and configure OpenSSH server for container debugging access.

set -e

apt-get update
apt-get install -y --no-install-recommends openssh-server ca-certificates wget curl

mkdir -p /var/run/sshd

# Configure SSH
sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config
sed -i 's/#PasswordAuthentication yes/PasswordAuthentication yes/' /etc/ssh/sshd_config
sed -i 's/#Port 22/Port 22/' /etc/ssh/sshd_config

# Set root password
echo 'root:password' | chpasswd

# Generate host keys
ssh-keygen -A

echo "SSH installation complete."
