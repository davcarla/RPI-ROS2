import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'smartcar_driver'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='David Carlaccini',
    maintainer_email='david.carlaccini@hotmail.it',
    description='ROS2 drivers for the Freenove 4WD Smart Car (Raspberry Pi 4, Jazzy).',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'motor_driver = smartcar_driver.motor_driver_node:main',
        ],
    },
)
