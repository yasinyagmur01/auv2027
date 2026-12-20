from setuptools import setup

package_name = 'auv_mav_bridge'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/bridge.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='qayra',
    maintainer_email='yasin@example.invalid',
    description='MAVLink kopru: FC ile ROS 2 arasinda tek gecis noktasi.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'bridge_node = auv_mav_bridge.bridge_node:main',
        ],
    },
)
