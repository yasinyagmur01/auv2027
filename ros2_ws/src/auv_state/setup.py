from setuptools import setup

package_name = 'auv_state'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/state.launch.py']),
        ('share/' + package_name + '/config', ['config/speed_table.csv']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='qayra',
    maintainer_email='yasin@example.invalid',
    description='Dikey durum ve dead reckoning.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'vertical_node = auv_state.vertical_node:main',
            'dr_node = auv_state.dr_node:main',
        ],
    },
)
