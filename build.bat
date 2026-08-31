@echo off
chcp 65001 > nul
echo ============================================
echo  학원 블로그 대행 관리 시스템 빌드 시작
echo ============================================

:: 이전 빌드 정리
if exist "dist\학원블로그대행" rmdir /s /q "dist\학원블로그대행"
if exist "build\학원블로그대행" rmdir /s /q "build\학원블로그대행"

:: PyInstaller 빌드
echo [1/2] PyInstaller 빌드 중...
pyinstaller academy_blog_agency.spec --noconfirm

if errorlevel 1 (
    echo [오류] 빌드 실패
    pause
    exit /b 1
)

:: .env.example 복사 (사용자가 .env 설정하도록)
echo [2/2] 배포 파일 준비 중...
if exist ".env.example" copy ".env.example" "dist\학원블로그대행\.env.example" > nul

echo.
echo ============================================
echo  빌드 완료: dist\학원블로그대행\
echo  실행파일:  dist\학원블로그대행\학원블로그대행.exe
echo ============================================
echo.
echo [사용법]
echo  1. dist\학원블로그대행\ 폴더를 원하는 곳에 복사
echo  2. 폴더 안에 .env 파일 생성 후 API 키 입력
echo  3. 학원블로그대행.exe 실행
echo.
pause
