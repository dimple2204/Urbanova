import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import axios from 'axios';

function VendorProfile() {
  const { id } = useParams();
  const [vendor, setVendor] = useState({});
  const [prompt, setPrompt] = useState('');

  useEffect(() => {
    // Fetch vendor data from API
    const fetchVendor = async () => {
      const token = localStorage.getItem('token');
      const res = await axios.get(`http://localhost:5000/vendors/${id}`, { headers: { Authorization: `Bearer ${token}` } });
      setVendor(res.data);
    };
    fetchVendor();
  }, [id]);

  const generateCatalog = async () => {
    const res = await axios.post('http://localhost:5000/generate-catalog', { vendor_id: id, prompt }, { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } });
    setVendor({ ...vendor, catalog: res.data.catalog });
  };

  return (
    <div>
      <h2>{vendor.name}</h2>
      <p>Catalog: {vendor.catalog}</p>
      <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Prompt for catalog" />
      <button onClick={generateCatalog}>Generate Catalog</button>
    </div>
  );
}

export default VendorProfile;