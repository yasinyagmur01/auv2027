from setuptools import setup

package_name = 'auv_control'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/hold.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='qayra',
    maintainer_email='yasin@example.invalid',
    description='Oto Kerteriz ve Oto Irtifa.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'hold_node = auv_control.hold_node:main',
        ],
    },
)
