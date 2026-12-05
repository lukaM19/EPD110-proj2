@echo on
docker run -it ^
            --rm ^
            --name ros2_dev_container ^
            -e DISPLAY=host.docker.internal:0 ^
            -p 8889:8889/udp ^
            -p 11111:11111/udp ^
            -v "%~dp0..":/ros2_ws ^
            -w /ros2_ws/Drone_Project ^
ros2_humble_dev
pause