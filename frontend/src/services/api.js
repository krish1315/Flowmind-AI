import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
});

export const fetchEmails = async (accessToken, refreshToken, userEmail) => {
  const response = await api.get(`/gmail/emails`, {
    params: {
      access_token: accessToken,
      refresh_token: refreshToken,
      user_email: userEmail,
    },
  });
  return response.data;
};

export const getEmailsByCategory = async (category, accessToken, refreshToken, userEmail) => {
  const response = await api.get(`/gmail/emails/category/${category}`, {
    params: {
      access_token: accessToken,
      refresh_token: refreshToken,
      user_email: userEmail,
    },
  });
  return response.data;
};

export const getCategories = async () => {
  const response = await api.get(`/gmail/emails/categories`);
  return response.data;
};

export const deleteEmail = async (gmailMessageId, accessToken, refreshToken) => {
  const response = await api.delete(`/gmail/delete-email/${gmailMessageId}`, {
    params: {
      access_token: accessToken,
      refresh_token: refreshToken,
    },
  });
  return response.data;
};

export const deleteUnwanted = async (accessToken, refreshToken, userEmail) => {
  const response = await api.delete(`/gmail/delete-unwanted`, {
    params: {
      access_token: accessToken,
      refresh_token: refreshToken,
      user_email: userEmail,
    },
  });
  return response.data;
};

export const generateEmailSummary = async (messageId, accessToken, refreshToken) => {
  const response = await api.get(`/gmail/summary/${messageId}`, {
    params: {
      access_token: accessToken,
      refresh_token: refreshToken,
    },
  });
  return response.data;
};

export const getInboxSummary = async (accessToken, refreshToken, userEmail) => {
  const response = await api.get(`/gmail/inbox-summary`, {
    params: {
      access_token: accessToken,
      refresh_token: refreshToken,
      user_email: userEmail,
    },
  });
  return response.data;
};

export const getDeadlines = async (userEmail) => {
  const response = await api.get(`/user/deadlines/${userEmail}`);
  return response.data;
};

export const getRecommendations = async () => {
  const response = await api.get(`/ai/recommendations`);
  return response.data;
};

export const detectWorkflows = async () => {
  const response = await api.get(`/ai/detect-workflows`);
  return response.data;
};

export const approveRecommendation = async (id) => {
  const response = await api.get(`/ai/approve/${id}`);
  return response.data;
};

export const loginWithGoogle = () => {
  window.location.href = `${API_BASE_URL}/auth/login`;
};

// ==================== User Profile ====================
export const getUserProfile = async (userEmail) => {
  const response = await api.get(`/user/profile/${userEmail}`);
  return response.data;
};

export const saveUserProfile = async (profileData) => {
  const response = await api.post(`/user/profile`, profileData);
  return response.data;
};

// ==================== Notifications ====================
export const getNotifications = async (userEmail) => {
  const response = await api.get(`/user/notifications/${userEmail}`);
  return response.data;
};

export const markNotificationRead = async (notificationId) => {
  const response = await api.put(`/user/notifications/${notificationId}/read`);
  return response.data;
};

export const deleteNotification = async (notificationId) => {
  const response = await api.delete(`/user/notifications/${notificationId}`);
  return response.data;
};

export const generateDemoNotifications = async (userEmail) => {
  const response = await api.post(`/user/notifications/generate-demo/${userEmail}`);
  return response.data;
};

// ==================== Dashboard Stats ====================
export const getDashboardStats = async (userEmail) => {
  const response = await api.get(`/user/dashboard/stats/${userEmail}`);
  return response.data;
};
