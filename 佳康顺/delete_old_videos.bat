@echo off
chcp 65001 >nul
cd /d D:\@kaifa\comfyui
echo 清理旧的H3测试视频...
del /f /q "轮椅高铁站_1080p竖_10s.mp4" 2>nul
del /f /q "轮椅高铁站_v2_1080p竖_10s.mp4" 2>nul
del /f /q "轮椅高铁站_v3_1080p竖_10s.mp4" 2>nul
del /f /q "h3_test_output.mp4" 2>nul
del /f /q "h3_e2e_test.mp4" 2>nul
echo.
echo 剩余根目录mp4:
dir /b *.mp4 2>nul
echo.
echo 最终成片目录 video\:
dir /b video\*.mp4 2>nul
pause
