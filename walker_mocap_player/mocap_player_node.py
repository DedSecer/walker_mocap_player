#!/usr/bin/env python3
"""
Motion Capture Player Node

This node reads motion capture data from a CSV file and publishes
JointState messages to control the Walker robot's arm joints.
"""

import csv
import os
import sys

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from ament_index_python.packages import get_package_share_directory


class MocapPlayerNode(Node):
    """Node that plays back motion capture data as joint states."""

    def __init__(self):
        super().__init__('mocap_player_node')

        # Declare parameters
        self.declare_parameter('csv_file', 'Hand2.csv')
        self.declare_parameter('playback_rate', 120.0)  # Hz
        self.declare_parameter('loop', True)

        # Get parameters
        csv_filename = self.get_parameter('csv_file').get_parameter_value().string_value
        self.playback_rate = self.get_parameter('playback_rate').get_parameter_value().double_value
        self.loop = self.get_parameter('loop').get_parameter_value().bool_value

        # Build path to CSV file
        package_share = get_package_share_directory('walker_mocap_player')
        csv_path = os.path.join(package_share, 'data', csv_filename)

        # Load CSV data
        self.mocap_data = self._load_csv(csv_path)
        self.current_frame = 0
        self.total_frames = len(self.mocap_data)

        self.get_logger().info(f'Loaded {self.total_frames} frames from {csv_filename}')

        # Progress bar settings
        self.progress_update_interval = max(1, int(self.playback_rate / 10))  # Update every 0.1 seconds
        self.progress_counter = 0
        self.progress_bar_printed = False  # Track if progress bar has been printed

        # Mapping from CSV columns to URDF joint names
        # CSV: lhumerus_x, lhumerus_y, lhumerus_z, lradius, rhumerus_x, rhumerus_y, rhumerus_z, rradius
        self.joint_mapping = {
            'lhumerus_x': 'shoulder_roll_l_joint',
            'lhumerus_y': 'shoulder_pitch_l_joint',
            'lhumerus_z': 'shoulder_yaw_l_joint',
            'lradius': 'elbow_pitch_l_joint',
            'rhumerus_x': 'shoulder_roll_r_joint',
            'rhumerus_y': 'shoulder_pitch_r_joint',
            'rhumerus_z': 'shoulder_yaw_r_joint',
            'rradius': 'elbow_pitch_r_joint',
        }

        # All robot joints (non-fixed)
        self.all_joints = [
            # Left leg
            'hip_roll_l_joint', 'hip_pitch_l_joint', 'hip_yaw_l_joint',
            'knee_pitch_l_joint', 'ankle_pitch_l_joint', 'ankle_roll_l_joint',
            # Right leg
            'hip_roll_r_joint', 'hip_pitch_r_joint', 'hip_yaw_r_joint',
            'knee_pitch_r_joint', 'ankle_pitch_r_joint', 'ankle_roll_r_joint',
            # Waist
            'waist_yaw_joint',
            # Head
            'head_yaw_joint', 'head_pitch_joint', 'head_roll_joint',
            # Left arm
            'shoulder_pitch_l_joint', 'shoulder_roll_l_joint', 'shoulder_yaw_l_joint',
            'elbow_pitch_l_joint', 'elbow_yaw_l_joint', 'wrist_pitch_l_joint', 'wrist_roll_l_joint',
            # Right arm
            'shoulder_pitch_r_joint', 'shoulder_roll_r_joint', 'shoulder_yaw_r_joint',
            'elbow_pitch_r_joint', 'elbow_yaw_r_joint', 'wrist_pitch_r_joint', 'wrist_roll_r_joint',
            # Left hand fingers
            'left_thumb_1_joint', 'left_thumb_2_joint', 'left_thumb_3_joint', 'left_thumb_4_joint',
            'left_index_1_joint', 'left_index_2_joint',
            'left_middle_1_joint', 'left_middle_2_joint',
            'left_ring_1_joint', 'left_ring_2_joint',
            'left_little_1_joint', 'left_little_2_joint',
            # Right hand fingers
            'right_thumb_1_joint', 'right_thumb_2_joint', 'right_thumb_3_joint', 'right_thumb_4_joint',
            'right_index_1_joint', 'right_index_2_joint',
            'right_middle_1_joint', 'right_middle_2_joint',
            'right_ring_1_joint', 'right_ring_2_joint',
            'right_little_1_joint', 'right_little_2_joint',
        ]

        # Create publisher
        self.joint_pub = self.create_publisher(JointState, 'joint_states', 10)

        # Create timer for playback
        timer_period = 1.0 / self.playback_rate
        self.timer = self.create_timer(timer_period, self.timer_callback)

        self.get_logger().info(f'Starting playback at {self.playback_rate} Hz')

    def _print_progress_bar(self):
        """Print a progress bar showing playback progress (updates in place)."""
        if self.total_frames == 0:
            return
        
        progress = (self.current_frame / self.total_frames) * 100
        bar_length = 50
        filled_length = int(bar_length * self.current_frame // self.total_frames)
        
        bar = '█' * filled_length + '░' * (bar_length - filled_length)
        
        # Calculate estimated time
        if self.current_frame > 0:
            elapsed_frames = self.current_frame
            elapsed_time = elapsed_frames / self.playback_rate
            remaining_frames = self.total_frames - self.current_frame
            if remaining_frames > 0:
                remaining_time = remaining_frames / self.playback_rate
                time_info = f' | 已用时: {elapsed_time:.1f}s | 剩余: {remaining_time:.1f}s'
            else:
                time_info = f' | 已用时: {elapsed_time:.1f}s'
        else:
            time_info = ''
        
        # Build progress bar string
        progress_str = f'进度: [{bar}] {progress:.1f}% ({self.current_frame}/{self.total_frames} 帧){time_info}'
        
        # Use \r to return to beginning of line and clear to end of line
        # This allows updating the same line instead of printing new lines
        if self.progress_bar_printed:
            # Clear the line and move cursor to beginning
            sys.stdout.write('\r\033[K')  # \r = return to start, \033[K = clear to end of line
        
        sys.stdout.write(progress_str)
        sys.stdout.flush()
        self.progress_bar_printed = True

    def _load_csv(self, csv_path: str) -> list:
        """Load motion capture data from CSV file."""
        data = []
        try:
            with open(csv_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    frame_data = {}
                    for key, value in row.items():
                        if key != 'frame':
                            frame_data[key] = float(value)
                    data.append(frame_data)
        except FileNotFoundError:
            self.get_logger().error(f'CSV file not found: {csv_path}')
        except Exception as e:
            self.get_logger().error(f'Error loading CSV: {e}')
        return data

    def timer_callback(self):
        """Publish joint states for current frame."""
        if self.current_frame >= self.total_frames:
            if self.loop:
                # Print newline before loop message
                if self.progress_bar_printed:
                    sys.stdout.write('\n')
                    sys.stdout.flush()
                    self.progress_bar_printed = False
                self.get_logger().info('播放完成，重新播放')
                self.current_frame = 0
                self.progress_counter = 0
            else:
                # Print newline before completion message
                if self.progress_bar_printed:
                    sys.stdout.write('\n')
                    sys.stdout.flush()
                    self.progress_bar_printed = False
                self.get_logger().info('Playback complete')
                self.timer.cancel()
                return

        # Get current frame data
        frame_data = self.mocap_data[self.current_frame]

        # Create JointState message
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = self.all_joints
        msg.position = []

        for joint_name in self.all_joints:
            position = 0.0
            # Check if this joint has mocap data
            for csv_col, urdf_joint in self.joint_mapping.items():
                if urdf_joint == joint_name and csv_col in frame_data:
                    position = frame_data[csv_col]
                    break
            msg.position.append(position)

        msg.velocity = []
        msg.effort = []

        self.joint_pub.publish(msg)
        
        # Update progress bar periodically
        self.progress_counter += 1
        if self.progress_counter >= self.progress_update_interval:
            self._print_progress_bar()
            self.progress_counter = 0
        
        self.current_frame += 1


def main(args=None):
    rclpy.init(args=args)
    node = MocapPlayerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        # Print newline on interrupt to ensure clean output
        if node.progress_bar_printed:
            sys.stdout.write('\n')
            sys.stdout.flush()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
