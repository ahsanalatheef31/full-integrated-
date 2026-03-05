import axios from 'axios';
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

export const BASE_URL = Platform.OS === 'web'
    ? 'http://localhost:8000/api'
    : 'http://192.168.1.10:8000/api';

export const api = axios.create({
    baseURL: BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});


// 🔐 AUTH TOKEN INTERCEPTOR
api.interceptors.request.use(async (request) => {
    const token = await SecureStore.getItemAsync('userToken');

    if (token) {
        request.headers.Authorization = `Token ${token}`;
    }

    return request;
});


// 🐞 DEBUG REQUEST LOGGER
api.interceptors.request.use(request => {
    console.log('Starting Request', JSON.stringify(request.url, null, 2));
    console.log('Request Headers:', JSON.stringify(request.headers, null, 2));
    return request;
});


// 🐞 DEBUG RESPONSE LOGGER
api.interceptors.response.use(response => {
    console.log('Response:', JSON.stringify(response.status, null, 2));
    return response;
}, error => {
    console.log('Response Error:', JSON.stringify(error.response?.data || error.message, null, 2));
    return Promise.reject(error);
});
