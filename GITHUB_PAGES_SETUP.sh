#!/bin/bash

# GitHub Pages Deployment Setup Script
# This script helps configure GitHub Pages for the AIEmployee repository

echo "🚀 GitHub Pages Setup"
echo "====================="
echo ""
echo "To enable GitHub Pages for this repository:"
echo ""
echo "1. Go to: https://github.com/qzstatick/AIEmployee/settings/pages"
echo ""
echo "2. Under 'Build and deployment', select:"
echo "   - Source: GitHub Actions"
echo ""
echo "3. The index.html file will be served at:"
echo "   https://qzstatick.github.io/AIEmployee/"
echo ""
echo "For manual deployment workflow setup, create '.github/workflows/deploy-pages.yml':"
echo ""
cat > /tmp/deploy-pages.yml << 'EOF'
name: Deploy to GitHub Pages

on:
  push:
    branches:
      - main
      - webllm-chat-demo
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: "pages"
  cancel-in-progress: false

jobs:
  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Pages
        uses: actions/configure-pages@v4

      - name: Upload artifact
        uses: actions/upload-pages-artifact@v3
        with:
          path: '.'

      - name: Deploy to GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v4
EOF

echo "Workflow configuration saved to: /tmp/deploy-pages.yml"
echo ""
echo "✅ Setup complete!"
