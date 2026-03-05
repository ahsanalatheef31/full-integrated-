import { useLocalSearchParams, useRouter } from 'expo-router';
import React, { useState } from 'react';
import { Alert, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { api } from '../../constants/api';
import { useAuth } from '../../context/AuthContext';

export default function VerifyOTP() {
    const { email } = useLocalSearchParams();
    const [otp, setOtp] = useState('');
    const [loading, setLoading] = useState(false);
    const { signUp } = useAuth();
    const router = useRouter();

    const handleVerify = async () => {
        if (!otp || otp.length !== 6) {
            Alert.alert('Error', 'Please enter a valid 6-digit OTP');
            return;
        }

        setLoading(true);
        try {
            const response = await api.post('/auth/verify-otp/', {
                email,
                otp,
            });

            if (response.data.token) {
                console.log('OTP verified successfully');
                await signUp(response.data.token);
            }
        } catch (error: any) {
            let msg = 'Verification failed';
            if (error.response?.data?.error) {
                msg = error.response.data.error;
            }
            Alert.alert('Error', msg);
        } finally {
            setLoading(false);
        }
    };

    return (
        <View className="flex-1 justify-center px-6 bg-white dark:bg-slate-900">
            <Text className="text-3xl font-bold mb-4 text-black dark:text-white">Verify Your Email</Text>
            <Text className="text-base text-gray-600 dark:text-gray-400 mb-8">
                We've sent a 6-digit one-time password to {email}. Please enter it below.
            </Text>

            <TextInput
                className="w-full bg-gray-100 dark:bg-slate-800 p-4 rounded-lg mb-6 text-black dark:text-white text-center text-2xl tracking-widest"
                placeholder="000000"
                placeholderTextColor="#9CA3AF"
                value={otp}
                onChangeText={setOtp}
                keyboardType="numeric"
                maxLength={6}
            />

            <TouchableOpacity
                className={`w-full bg-blue-600 p-4 rounded-lg items-center ${loading ? 'opacity-70' : ''}`}
                onPress={handleVerify}
                disabled={loading}
            >
                <Text className="text-white font-bold text-lg">
                    {loading ? 'Verifying...' : 'Verify OTP'}
                </Text>
            </TouchableOpacity>
        </View>
    );
}
