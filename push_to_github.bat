@echo off
echo ========================================
echo   GitHub Push Script for InventoryAI
echo ========================================
echo.

echo Step 1: Installing Git...
winget install Git.Git --accept-source-agreements --accept-package-agreements -h

echo.
echo Step 2: Please restart your terminal after Git installs
echo Then run these commands manually:
echo.
echo    cd path\to\your\project
echo    git init
echo    git add .
echo    git commit -m "InventoryAI Agent - Initial commit"
echo    git remote add origin https://github.com/aniruddhanadageri09/Inventory-Management.git
echo    git push -u origin main
echo.
pause