@echo on
docker run -it ^
            --rm ^
            --name ros2_dev_container ^
            -e DISPLAY=host.docker.internal:0 ^
            -p 8889:8889/udp ^
            -p 11111:11111/udp ^
            -v "C:\Users\lukam\Documents\VScode\ROS2_Humble\workspaces\dev_workspace":/ros2_ws ^
ros2_humble_dev
pause