import { useState, useEffect } from 'react';
import axios from 'axios';
import { GoogleMap, LoadScript, Marker } from '@react-google-maps/api';
import { useNavigate } from 'react-router-dom';

const mapContainerStyle = { height: '400px', width: '100%' };
const googleMapsApiKey = 'YOUR_GOOGLE_MAPS_KEY';

function Dashboard() {
  const [vendors, setVendors] = useState([]);
  const [position, setPosition] = useState({ lat: 0, lng: 0 });
  const [filters, setFilters] = useState({ category: '', min_rating: 0 });
  const navigate = useNavigate();

  useEffect(() => {
    navigator.geolocation.getCurrentPosition((pos) => {
      setPosition({ lat: pos.coords.latitude, lng: pos.coords.longitude });
    });

    fetchVendors();
  }, [filters]);

  const fetchVendors = async () => {
    const token = localStorage.getItem('token');
    const params = { lat: position.lat, lon: position.lng, ...filters };
    const res = await axios.get('http://localhost:5000/vendors', { params, headers: { Authorization: `Bearer ${token}` } });
    setVendors(res.data);
  };

  const handleChat = (phone) => {
    window.open(`https://wa.me/${phone}`, '_blank');
  };

  const handlePayment = async (amount) => {
    const res = await axios.post('http://localhost:5000/create-order', { amount: amount * 100 }, { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } });
    const options = {
      key: 'YOUR_RAZORPAY_KEY_ID',
      amount: res.data.amount,
      currency: 'INR',
      order_id: res.data.id,
      handler: (response) => { console.log(response); }  // Handle success
    };
    const rzp = new window.Razorpay(options);
    rzp.open();
  };

  return (
    <div>
      <LoadScript googleMapsApiKey={googleMapsApiKey}>
        <GoogleMap mapContainerStyle={mapContainerStyle} center={position} zoom={13}>
          {vendors.map((v) => <Marker key={v.id} position={{ lat: v.latitude, lng: v.longitude }} />)}
        </GoogleMap>
      </LoadScript>
      <div>
        <input placeholder="Category" onChange={(e) => setFilters({ ...filters, category: e.target.value })} />
        <input type="number" placeholder="Min Rating" onChange={(e) => setFilters({ ...filters, min_rating: e.target.value })} />
      </div>
      <ul>
        {vendors.map((v) => (
          <li key={v.id}>
            {v.name} - Rating: {v.rating} - Distance: {v.distance} km
            <button onClick={() => navigate(`/vendor/${v.id}`)}>View</button>
            <button onClick={() => handleChat(v.phone)}>Chat on WhatsApp</button>
            <button onClick={() => handlePayment(100)}>Pay ₹100</button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default Dashboard;