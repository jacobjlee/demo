import Head from "next/head";
import Link from "next/link";
import { useRouter } from "next/router";
import { useState } from "react";
import { Modal, Form, Button, Input, Checkbox, message, Alert, Select } from "antd";


type Mode = "login" | "register";
type Role = "user" | "retailer" | "tech";

  function routeByRole(role: string | undefined, router: any) {
  switch (role) {
    case "retailer":
      router.push("/retailer_platform");
      break;
    case "tech":
      router.push("/tech_dashboard");
      break;
    case "user":
      router.push("/user_profile");
      break;
    default:
      router.push("/");
      break;
  }
}
    export default function Login() {                            
    const router = useRouter();                            
    const [showAuth, setShowAuth] = useState(false);    
    const [mode, setMode] = useState<Mode>("login");      
    const [loading, setLoading] = useState(false);             
    const [msg, contextHolder] = message.useMessage();          

    const openWith = (m: Mode) => {                          
      setMode(m);                               
      setShowAuth(true);                                        
  };                    

  // submit handler
  async function onSubmit(values: any) {
    setLoading(true); 
    try {
      const email = String(values.email || "").trim();
      const password = String(values.password || "");

      if (!email || !password) {
          msg.error("Please enter email and password");
          return;
    }

      const display_name =
      values.display_name || (email.includes("@") ? email.split("@")[0] : "User");
      const role: Role = values.role || "user"; 

      let response: Response;

        if (mode === "register") {
          // Route to different registration endpoints based on role
          let registerUrl = "/api/users/register";
          const requestData: any = { email, password, display_name };
          
          if (role === "retailer") {
            registerUrl = "/api/users/register/retailer";
            // Retailer requires shop_name
            requestData.shop_name = requestData.display_name || "My Shop";
          } else if (role === "tech") {
            // Tech user - use base register (backend needs to support tech role)
            registerUrl = "/api/users/register";
            // Note: Backend create_base_user doesn't handle tech role yet
            // You may need to create a tech registration endpoint
          }
          // else: role === "user" -> use default /api/users/register
          
          response = await fetch(registerUrl, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(requestData),
          });
        } else {
          // Login
          response = await fetch("/api/users/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password }),
          });
        }

        if (!response.ok) {
        let errMsg = mode === "register" ? "Registration failed" : "Invalid email or password";
        try {
          const t = await response.text();
          const j = t ? JSON.parse(t) : {};
          errMsg = j.error || j.message || j.detail || errMsg;
        } catch {}
        msg.error(errMsg);
        return;
    }


      const data = await response.json();
      const user = data?.user || {};
      const userId = user.user_id ?? user.id ?? null;
    
      // optional: remember user
      const remember = !!values.remember;
      const payload = { email: email, ts: Date.now() };
      if (remember && typeof window !== "undefined") {
        localStorage.setItem("aioutfit_auth", JSON.stringify(payload));
      }
      if (mode === "register") {
      msg.success("Registered. Please sign in");
      setMode("login");         
      // setShowAuth(true)
      return;             
    }

      
      msg.success("Signed in");
      // Get role from response (user.role or user.user_type)
      // Backend to_dict() returns "role" field based on user_type
      const roleFromResp: string | undefined = user?.role ?? user?.user_type ?? data?.role;
      console.log("[LOGIN] Routing with role:", roleFromResp, "user object:", user); // Debug log
      routeByRole(roleFromResp, router);
      setShowAuth(false);
    } finally {
      setLoading(false);
    }
  }



  return (
    <>
      <Head>
        <title>Login - AIOutfit</title>
        <meta name="description" content="Login to AIOutfit" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="/favicon.ico" />
      </Head>

      {contextHolder}

      <div className="min-h-screen bg-gray-50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
        <div className="sm:mx-auto sm:w-full sm:max-w-md">
          <div className="text-center">
            <h1 className="text-3xl font-bold text-gray-900 mb-2">AIOutfit</h1>
            <h2 className="text-2xl font-semibold text-gray-700">Sign in to your account</h2>
          </div>
        </div>

        <div className="sm:mx-auto sm:w-full sm:max-w-md">
          <div className="bg-white py-8 px-4 shadow sm:rounded-lg sm:px-10">
            <div className="flex gap-3">
              <button
                type="button"
                onClick={() => openWith("login")}
                className="flex-1 inline-flex justify-center py-2 px-4 rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
              >
                Log in
              </button>
              <button
                type="button"
                onClick={() => openWith("register")}
                className="flex-1 inline-flex justify-center py-2 px-4 rounded-md shadow-sm text-sm font-medium text-white bg-violet-600 hover:bg-violet-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-violet-500"
              >
                Register
              </button>
            </div>

            <div className="mt-6 text-center">
              <Link href="/" className="text-sm text-violet-600 hover:text-violet-500">
                ← Back to home
              </Link>
            </div>
          </div>
        </div>
      </div>

      <Modal
        open={showAuth}
        onCancel={() => setShowAuth(false)}
        footer={null}
        title={mode === "login" ? "Log in" : "Sign up"}
        destroyOnHidden
        centered
      >
        <Form layout="vertical" onFinish={onSubmit}>
          {mode === "register" && (
            <>
              <Form.Item label="Display name" name="display_name">
                <Input placeholder="How should we call you?" />
              </Form.Item>

          <Form.Item
            label = "Role" 
            name = "role"
            rules = {[{ required: true, message: "Please select your role" }]}
            >
            <Select
            options = {
              [
            { label: "User", value: "user" },
            { label: "Retailer", value: "retailer" },
            { label: "Tech", value: "tech" },
          ]}placeholder="Select your role"
          />
          </Form.Item>
          </>
          )}

          <Form.Item
            label="Email"
            name="email"
            rules={[
              { required: true, message: "Please enter email" },
              { type: "email", message: "Invalid email" },
            ]}
          >
            <Input placeholder="Please enter your email" />
          </Form.Item>

          <Form.Item
            label="Password"
            name="password"
            rules={[
              { required: true, message: "Please enter password" },
              { min: 8, message: "At least 8 characters" },
            ]}
          >
            <Input.Password placeholder="••••••••" disabled={loading} />
          </Form.Item>

          {mode === "login" && (
            <Form.Item name="remember" valuePropName="checked" className="!mb-2">
              <Checkbox disabled={loading}>Remember me</Checkbox>
            </Form.Item>
          )}

          <Button type="primary" htmlType="submit" block loading={loading}>
            {mode === "login" ? "Sign in" : "Create account"}
          </Button>

          <div className="mt-3 text-sm text-center">
            {mode === "login" ? (
              <>
                No account?{" "}
                <button type="button" className="text-blue-600" onClick={() => setMode("register")}>
                  Register
                </button>
              </>
            ) : (
              <>
                Already have an account?{" "}
                <button type="button" className="text-blue-600" onClick={() => setMode("login")}>
                  Log in
                </button>
              </>
            )}
          </div>
        </Form>
      </Modal>
    </>
  );
}
