from glob import glob

from setuptools import setup

package_name = 'auv_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='qayra',
    maintainer_email='yasin@example.invalid',
    description='Yigin baslatici ve saha hazirlik kontrolu.',
    license='MIT',
    entry_points={
        'console_scripts': [
            'hazirlik = auv_bringup.hazirlik:main',
            'kayit_node = auv_bringup.kayit_node:main',
        ],
    },
)
