import { useState, useEffect } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import axios from "axios";
import { API } from "@/App";
import Navbar from "@/components/Navbar";
import { Button } from "@/components/ui/button";
import { CheckCircle, Loader2 } from "lucide-react";

const OrderSuccessPage = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const sessionId = searchParams.get("session_id");
  const [status, setStatus] = useState("checking");
  const [attempts, setAttempts] = useState(0);
  const maxAttempts = 5;

  useEffect(() => {
    if (sessionId) {
      pollPaymentStatus();
    } else {
      setStatus("error");
    }
  }, [sessionId]);

  const pollPaymentStatus = async () => {
    if (attempts >= maxAttempts) {
      setStatus("timeout");
      return;
    }

    try {
      const res = await axios.get(`${API}/checkout/status/${sessionId}`);
      
      if (res.data.payment_status === "paid") {
        setStatus("success");
        return;
      } else if (res.data.payment_status === "expired") {
        setStatus("expired");
        return;
      }

      // Continue polling
      setAttempts(prev => prev + 1);
      setTimeout(pollPaymentStatus, 2000);
    } catch (error) {
      console.error("Error checking payment status:", error);
      setStatus("error");
    }
  };

  return (
    <div className="min-h-screen bg-white">
      <Navbar />
      
      <div className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="text-center">
          {status === "checking" && (
            <>
              <Loader2 className="h-16 w-16 mx-auto mb-6 animate-spin text-gray-400" />
              <h1 className="text-3xl font-bold mb-4">Processing your payment...</h1>
              <p className="text-gray-600">Please wait while we confirm your order</p>
            </>
          )}

          {status === "success" && (
            <>
              <CheckCircle className="h-16 w-16 mx-auto mb-6 text-green-500" />
              <h1 className="text-4xl font-bold mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>
                Order Confirmed!
              </h1>
              <p className="text-lg text-gray-600 mb-8">
                Thank you for your purchase. Your order has been successfully placed.
              </p>
              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                <Button
                  data-testid="view-orders-btn"
                  onClick={() => navigate("/dashboard")}
                  className="bg-black text-white hover:bg-gray-800 rounded-full px-8"
                >
                  View Orders
                </Button>
                <Button
                  onClick={() => navigate("/products")}
                  variant="outline"
                  className="border-2 border-black hover:bg-black hover:text-white rounded-full px-8"
                >
                  Continue Shopping
                </Button>
              </div>
            </>
          )}

          {(status === "error" || status === "timeout" || status === "expired") && (
            <>
              <div className="h-16 w-16 mx-auto mb-6 rounded-full bg-red-100 flex items-center justify-center">
                <span className="text-3xl text-red-500">✕</span>
              </div>
              <h1 className="text-3xl font-bold mb-4">Payment {status === "expired" ? "Expired" : "Failed"}</h1>
              <p className="text-gray-600 mb-8">
                {status === "timeout" 
                  ? "Payment verification timed out. Please check your email for confirmation."
                  : status === "expired"
                  ? "Your payment session has expired. Please try again."
                  : "Something went wrong with your payment. Please try again."}
              </p>
              <Button
                onClick={() => navigate("/cart")}
                className="bg-black text-white hover:bg-gray-800 rounded-full px-8"
              >
                Back to Cart
              </Button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default OrderSuccessPage;