/**
 * Production environment.
 *
 * Point apiUrl at the deployed backend. The value below matches the service
 * name in render.yaml; change it if the service is renamed or hosted
 * elsewhere. An empty string makes the frontend call its own origin, which is
 * correct only when a reverse proxy fronts both apps.
 */
export const environment = {
  production: true,
  apiUrl: 'https://phishlens-api.onrender.com'
};
