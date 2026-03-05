import { api } from '@/constants/api';
import React, { useEffect, useState } from 'react';
import {
  Image,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View
} from 'react-native';

export default function AlertsPage() {

  const [alerts, setAlerts] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const fetchAlerts = async () => {
    try {

      const response = await api.get('/alerts/');
      setAlerts(response.data);

    } catch (error) {

      console.error('Failed to fetch alerts', error);

    }
  };

  const onRefresh = async () => {

    setRefreshing(true);

    await fetchAlerts();

    setRefreshing(false);

  };

  useEffect(() => {

    fetchAlerts();

    // Poll alerts every 3 seconds for near real-time updates
    const interval = setInterval(fetchAlerts, 3000);

    return () => clearInterval(interval);

  }, []);

  return (

    <View style={styles.container}>

      <Text style={styles.heading}>Alerts</Text>

      <ScrollView
        contentContainerStyle={styles.alertList}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            tintColor="#fff"
          />
        }
      >

        {alerts.length === 0 ? (

          <Text style={{ color: 'gray', textAlign: 'center', marginTop: 20 }}>
            No alerts found.
          </Text>

        ) : (

          alerts.map((alert: any) => (

            <TouchableOpacity key={alert.id} style={styles.alertItem}>

              <View style={styles.iconContainer}>

                <Text style={styles.icon}>
                  {alert.weapon_type?.toLowerCase().includes('knife')
                    ? '🔪'
                    : alert.weapon_type?.toLowerCase().includes('gun')
                      ? '🔫'
                      : '🚨'}
                </Text>

              </View>

              <View style={styles.messageContainer}>

                <Text style={styles.message}>
                  {alert.formatted_message}
                </Text>

                {/* SNAPSHOT IMAGE */}

                {alert.snapshot_url && (
                  <Image
                    source={{ uri: alert.snapshot_url }}
                    style={styles.snapshot}
                    resizeMode="cover"
                  />
                )}

                <Text style={styles.time}>
                  {new Date(alert.timestamp).toLocaleString()}
                </Text>

              </View>

            </TouchableOpacity>

          ))

        )}

      </ScrollView>

    </View>

  );

}

const styles = StyleSheet.create({

  container: {
    flex: 1,
    backgroundColor: '#0a0f18ff',
    paddingTop: 40,
    paddingHorizontal: 10,
  },

  heading: {
    color: 'white',
    fontSize: 28,
    fontWeight: 'bold',
    marginBottom: 20,
    textAlign: 'center',
  },

  alertList: {
    paddingBottom: 80,
  },

  alertItem: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    backgroundColor: 'rgba(255,255,255,0.1)',
    padding: 12,
    borderRadius: 15,
    marginBottom: 12,
  },

  iconContainer: {
    width: 45,
    height: 45,
    borderRadius: 50,
    backgroundColor: 'rgba(255,255,255,0.15)',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },

  icon: {
    fontSize: 24,
  },

  messageContainer: {
    flex: 1,
  },

  message: {
    color: 'white',
    fontSize: 15,
    marginBottom: 6,
  },

  snapshot: {
    width: '100%',
    height: 160,
    borderRadius: 10,
    marginTop: 6,
    marginBottom: 6,
  },

  time: {
    color: '#aaa',
    fontSize: 12,
  },

});
