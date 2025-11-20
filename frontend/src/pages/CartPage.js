import { useState, useEffect, useContext } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { API, AuthContext } from "@/App";
import Navbar from "@/components/Navbar";
import { Button } from "@/components/ui/button";
import { Trash2, ShoppingBag } from "lucide-react";
import { toast } from "sonner";

const CartPage = () => {
  const navigate = useNavigate();
  const { user, sessionId } = useContext(AuthContext);
  const [cart, setCart] = useState({ items: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadCart();
  }, [user, sessionId]);

  const loadCart = async () => {
    try {
      const token = localStorage.getItem("token");
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const params = !token ? `?session_id=${sessionId}` : "";
      
      const res = await axios.get(`${API}/cart${params}`, { headers });
      setCart(res.data);
    } catch (error) {
      console.error("Error loading cart:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveItem = async (productId, size, color) => {
    try {
      const token = localStorage.getItem("token");
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const params = !token ? `?session_id=${sessionId}` : "";
      
      await axios.delete(`${API}/cart/${productId}?size=${size}&color=${color}${!token ? `&session_id=${sessionId}` : ''}`, { headers });
      toast.success("Item removed from cart");
      loadCart();
    } catch (error) {
      toast.error("Failed to remove item");
    }
  };

  const calculateTotal = () => {
    return cart.items.reduce((sum, item) => sum + (item.product.price * item.quantity), 0);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-white">
        <Navbar />
        <div className="flex justify-center items-center py-20">
          <div className="spinner" />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white">
      <Navbar />
      
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <h1 className="text-4xl font-bold mb-8" style={{ fontFamily: 'Playfair Display, serif' }}>Shopping Cart</h1>
        
        {cart.items.length === 0 ? (
          <div className="text-center py-20">
            <ShoppingBag className="h-24 w-24 mx-auto mb-4 text-gray-300" />
            <p className="text-xl text-gray-600 mb-6">Your cart is empty</p>
            <Button
              onClick={() => navigate("/products")}
              className="bg-black text-white hover:bg-gray-800 rounded-full px-8"
            >
              Start Shopping
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Cart Items */}
            <div data-testid="cart-items" className="lg:col-span-2 space-y-4">
              {cart.items.map((item, idx) => (
                <div
                  key={idx}
                  data-testid={`cart-item-${idx}`}
                  className="flex gap-4 p-4 border rounded-lg"
                >
                  <div className="w-24 h-32 bg-gray-100 rounded-lg overflow-hidden flex-shrink-0">
                    <img
                      src={item.product.images[0]}
                      alt={item.product.name}
                      className="w-full h-full object-cover"
                    />
                  </div>
                  
                  <div className="flex-1">
                    <h3 className="font-semibold text-lg mb-1">{item.product.name}</h3>
                    <p className="text-sm text-gray-600 mb-2">
                      Size: {item.size} | Color: <span className="capitalize">{item.color}</span>
                    </p>
                    <p className="font-bold">₹{item.product.price.toLocaleString()}</p>
                    <p className="text-sm text-gray-600">Qty: {item.quantity}</p>
                  </div>
                  
                  <button
                    data-testid={`remove-item-${idx}`}
                    onClick={() => handleRemoveItem(item.product_id, item.size, item.color)}
                    className="text-red-500 hover:text-red-700 p-2"
                  >
                    <Trash2 className="h-5 w-5" />
                  </button>
                </div>
              ))}
            </div>

            {/* Summary */}
            <div className="lg:col-span-1">
              <div data-testid="cart-summary" className="border rounded-lg p-6 sticky top-24">
                <h2 className="text-2xl font-bold mb-6">Order Summary</h2>
                
                <div className="space-y-3 mb-6">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Subtotal</span>
                    <span className="font-semibold">₹{calculateTotal().toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Shipping</span>
                    <span className="font-semibold">{calculateTotal() >= 2999 ? "Free" : "₹100"}</span>
                  </div>
                  <div className="border-t pt-3 flex justify-between">
                    <span className="text-lg font-bold">Total</span>
                    <span className="text-lg font-bold">
                      ₹{(calculateTotal() >= 2999 ? calculateTotal() : calculateTotal() + 100).toLocaleString()}
                    </span>
                  </div>
                </div>
                
                <Button
                  data-testid="checkout-btn"
                  onClick={() => navigate("/checkout")}
                  className="w-full bg-black text-white hover:bg-gray-800 py-6 text-base rounded-full"
                >
                  Proceed to Checkout
                </Button>
                
                <Button
                  onClick={() => navigate("/products")}
                  variant="outline"
                  className="w-full mt-3 border-2 border-black hover:bg-black hover:text-white rounded-full"
                >
                  Continue Shopping
                </Button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default CartPage;